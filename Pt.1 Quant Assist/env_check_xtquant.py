import sys


def main() -> int:
    print("== 环境联通检查：xtquant / QMT ==")

    try:
        import xtquant  # noqa: F401
        print("[OK] xtquant 已可导入")
    except Exception as exc:
        print(f"[FAIL] xtquant 导入失败：{exc}")
        print("请先在当前 Python 环境安装 xtquant 后再重试。")
        return 1

    print("[NOTE] 请确保 QMT (miniQMT) 客户端已启动并处于登录状态。")
    print("[NEXT] 如需继续联通测试，请在此脚本中补充 xtquant.xtdata 的拉取调用。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
