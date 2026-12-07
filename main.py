import sys

if __name__ == '__main__':
    if '--self-test' in sys.argv:
        from fxjpeg.selftest import main as self_test
        sys.exit(self_test(sys.argv[sys.argv.index('--self-test') + 1:]))
    from fxjpeg.app import main
    main()
