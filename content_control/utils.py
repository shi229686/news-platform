class DFAFilter:
    """Aho-Corasick style DFA for sensitive-word matching.

    Matching is case-insensitive; both check() and filter() preserve the
    original text so callers never get unexpectedly lower-cased content.
    """

    def __init__(self):
        self.root = {}
        self._loaded = False

    def add_word(self, word):
        node = self.root
        for char in (word or '').strip().lower():
            node = node.setdefault(char, {'_end_': False})
        node['_end_'] = True

    def add_words(self, words):
        for word in words:
            self.add_word(word)
        self._loaded = True

    def check(self, text):
        if not text:
            return []
        lowered = text.lower()
        found = []
        length = len(lowered)
        for i in range(length):
            node = self.root
            j = i
            while j < length and lowered[j] in node:
                node = node[lowered[j]]
                if node.get('_end_'):
                    found.append(lowered[i:j + 1])
                j += 1
        # de-duplicate while keeping a deterministic order
        return sorted(set(found))

    def filter(self, text, replace_char='*'):
        """Replace every sensitive word with replace_char, preserving case."""
        if not text:
            return text
        lowered = text.lower()
        result = list(text)
        length = len(lowered)
        for i in range(length):
            node = self.root
            j = i
            while j < length and lowered[j] in node:
                node = node[lowered[j]]
                if node.get('_end_'):
                    for k in range(i, j + 1):
                        result[k] = replace_char
                    break
                j += 1
        return ''.join(result)

    def contains_sensitive(self, text):
        return len(self.check(text)) > 0
