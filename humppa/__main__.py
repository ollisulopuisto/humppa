import sys

if len(sys.argv) > 1 and sys.argv[1] == "live":
    from .live_cli import main

    raise SystemExit(main(sys.argv[2:]))

if len(sys.argv) > 1 and sys.argv[1] == "takes":
    from .takes import main

    raise SystemExit(main(sys.argv[2:]))

if len(sys.argv) > 1 and sys.argv[1] == "song":
    from .song_cli import main

    raise SystemExit(main(sys.argv[2:]))

from .cli import main

raise SystemExit(main())
