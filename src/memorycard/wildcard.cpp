// AI-assisted reconstruction of the local tasks.cpp matcher; see card-interface-lifecycle.md.
static int WildCardCompare(char *pattern, char *text) {
    char *retryText = 0, *retryPattern = 0;
    while (*text && *pattern != '*') {
        if (*pattern != *text && *pattern != '?') return 1;
        pattern++; text++;
    }
    while (*text) {
        if (*pattern == '*') {
            if (!*++pattern) return 0;
            retryPattern = pattern;
            retryText = text + 1;
        } else if (*pattern == *text || *pattern == '?') { pattern++; text++; }
        else { pattern = retryPattern; text = retryText++; }
    }
    while (*pattern == '*') pattern++;
    return *pattern;
}
