class NoIndexForPrivatePathsMiddleware:
    PRIVATE_PREFIXES = (
        "/staff-portal/",
        "/chatgpt/",
        "/help-desk/",
        "/prompts/",
        "/telegram/",
        "/twitter/",
        "/email-marketing/", 
        "/image-generator/",
        "/ckeditor5/",
        "/__reload__/",
        "/admin/", 
        "/account/", 
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resp = self.get_response(request)
        for prefix in self.PRIVATE_PREFIXES:
            if request.path.startswith(prefix):
                resp["X-Robots-Tag"] = "noindex, nofollow, noarchive"
                break
        return resp
