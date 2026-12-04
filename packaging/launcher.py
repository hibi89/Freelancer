"""Development desktop entry; preserve explicit CLI and native fallback."""
import sys


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == '--scan':
        from ax_web_inspector.static_scan import main as scan_main
        return scan_main(args[1:])
    if args and args[0] == '--native-ui':
        from ax_web_inspector.gui import main as gui_main
        return gui_main(args[1:])
    if '--self-test' in args or '--self-test-full' in args:
        from ax_web_inspector.gui import main as gui_main
        return gui_main(args)
    if args and args[0] == '--web-ui':
        args = args[1:]
    from ax_web_inspector.gui_web_host import main as web_main
    return web_main(args)


if __name__ == '__main__':
    raise SystemExit(main())
