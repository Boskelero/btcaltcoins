import re

BOT_PATTERNS = [
    r"googlebot", r"bingbot", r"slurp", r"duckduckbot", r"baiduspider", r"yandex",
    r"facebookexternalhit", r"facebot", r"twitterbot", r"linkedinbot", r"slackbot",
    r"whatsapp", r"telegrambot", r"vkshare", r"quora link preview", r"embedly",
    r"bufferbot", r"pinterest", r"flipboard", r"tumblr",
    r"crawler", r"spider", r"bot",                # generic catch-alls
    r"headlesschrome", r"puppeteer", r"phantomjs",
    r"python-requests", r"curl", r"wget",
    r"ahrefs", r"semrush", r"mj12bot", r"screaming frog",
    r"urlbox", r"browshot", r"pagespeed", r"lighthouse", r"gtmetrix", r"uptime",
    r"ia_archiver",
]
_BOT_RE = re.compile("|".join(BOT_PATTERNS), re.I)

def is_bot(request) -> bool:
    ua = (request.META.get("HTTP_USER_AGENT") or "")
    return bool(_BOT_RE.search(ua))
