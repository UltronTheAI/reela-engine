"""Retired unsafe helper: production assets must be generated independently."""


def main() -> None:
    raise RuntimeError(
        'This importer is disabled. Generate independent production images; '
        'never split AI sprite sheets or contact sheets.'
    )


if __name__ == '__main__':
    main()
