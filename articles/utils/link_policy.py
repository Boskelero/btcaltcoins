# utils/link_policy.py
# using this with the Handle Google Docs
# Make sure dup a tag gets No Follow

from collections import defaultdict
from urllib.parse import urlparse

class LinkPolicy:
    """
    Tracks how many times each domain has appeared.
    First link to a domain → dofollow
    Subsequent links       → nofollow
    """
    def __init__(self):
        self.counts = defaultdict(int)

    def attrs_for(self, url: str) -> str:
        domain = urlparse(url).netloc.lower()
        self.counts[domain] += 1
        if self.counts[domain] == 1:
            return 'target="_blank"'                    # do-follow
        return 'target="_blank" rel="nofollow"'        # no-follow after first
