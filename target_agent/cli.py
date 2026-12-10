import argparse
import json
from pathlib import Path
import sys

from .engine import run, verify
from .models import Question
from .planner import plan_with_ollama


def main(argv=None):
    parser = argparse.ArgumentParser(description="可追溯的靶点候选尽调工作流")
    sub = parser.add_subparsers(dest="command", required=True)
    execute = sub.add_parser("run", help="执行指定候选的证据检索及导入")
    execute.add_argument("question", type=Path)
    execute.add_argument("--evidence", action="append", default=[], type=Path, help="额外证据 JSON；可重复")
    execute.add_argument("--output", default="runs", type=Path)
    execute.add_argument("--offline", action="store_true", help="不发起任何在线查询")
    execute.add_argument("--refresh", action="store_true", help="刷新在线响应缓存")
    execute.add_argument("--model", help="可选：已在本地 Ollama 安装的模型名，仅用于模块排序")
    execute.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    demo = sub.add_parser("demo", help="使用明确标记的合成证据运行离线演示")
    demo.add_argument("--output", default="runs", type=Path)
    check = sub.add_parser("verify", help="核查产物 hash 和 claim 引用")
    check.add_argument("run_dir", type=Path)
    research = sub.add_parser("research", help="疾病驱动自主研究（需要支持工具调用的模型）")
    research.add_argument("question")
    research.add_argument("--output", default="research_runs", type=Path)
    research.add_argument("--db", default="data/evidence.sqlite3")
    research.add_argument("--max-steps", type=int, default=16)
    research.add_argument("--max-calls", type=int, default=30)
    research.add_argument("--max-seconds", type=int, default=600)
    args = parser.parse_args(argv)
    try:
        if args.command == "research":
            import os
            from .model_client import ModelClient
            from .research_agent import ResearchAgent
            config = {}
            if not os.environ.get("TARGET_AGENT_API_KEY"):
                try:
                    from .settings import load
                    config = load()
                except (ImportError, OSError):
                    pass
            key = os.environ.get("TARGET_AGENT_API_KEY") or config.get("api_key", "")
            if not key:
                raise ValueError("请在界面保存模型配置，或设置 TARGET_AGENT_API_KEY 环境变量。")
            client = ModelClient(os.environ.get("TARGET_AGENT_BASE_URL") or config.get("base_url", "https://api.deepseek.com"), key, os.environ.get("TARGET_AGENT_MODEL") or config.get("model", "deepseek-chat"), config.get("timeout", 60))
            root, manifest = ResearchAgent(client, args.output, args.db, args.max_steps, args.max_calls, args.max_seconds).run(args.question)
            print(json.dumps({"run_dir":str(root.resolve()), **manifest},ensure_ascii=False,indent=2))
            return 0 if manifest["status"] == "completed" else 2
        if args.command == "verify":
            errors = verify(args.run_dir)
            print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2))
            return 1 if errors else 0
        if args.command == "demo":
            path = Path(__file__).resolve().parent / "examples" / "demo_question.json"
        else:
            path = args.question.resolve()
        q = Question.from_dict(json.loads(path.read_text()))
        paths = [(path.parent / p).resolve() for p in q.evidence_files]
        paths.extend(p.resolve() for p in getattr(args, "evidence", []))
        modules, planner_record = None, None
        if getattr(args, "model", None):
            if args.offline:
                raise ValueError("--offline disables all model and data requests; omit --model")
            modules, planner_record = plan_with_ollama(q, args.model, args.ollama_url)
        root, manifest = run(q, args.output, paths, offline=args.command == "demo" or args.offline,
                             refresh=getattr(args, "refresh", False), synthetic=args.command == "demo",
                             module_order=modules, planner_record=planner_record)
        print(json.dumps({"run_dir": str(root), "report": str(root / "report.md"),
                          "status": manifest["status"], "synthetic": manifest["synthetic"],
                          "failed_or_blocked_steps": manifest["failed_or_blocked_steps"]}, ensure_ascii=False, indent=2))
        return 2 if manifest["status"] == "partial" else 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
