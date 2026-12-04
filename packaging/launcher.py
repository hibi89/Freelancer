"""Single entry point for development GUI, self-test, and scoped CLI."""
import sys


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == '--scan':
        # Reuse the original CLI parser and approval/scope checks unchanged.
        from ax_web_inspector.static_scan import main as scan_main
        return scan_main(args[1:])
    from ax_web_inspector.gui import main as gui_main
    return gui_main(args)


if __name__ == '__main__':
    raise SystemExit(main())
