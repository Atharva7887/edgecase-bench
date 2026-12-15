import fnmatch


def glob_match(pattern, path):
    return fnmatch.fnmatchcase(path, pattern)
