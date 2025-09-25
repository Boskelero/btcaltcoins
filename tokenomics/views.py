# tokenomics/views.py
from django.shortcuts import render
from django.core.paginator import Paginator
from .tokenData import fetch_cryptorank_data, fetch_global_market

def tokenomics_dashboard(request):
    global_market = fetch_global_market()

    # Fetch full set (500)
    all_tokens = fetch_cryptorank_data(total_tokens=500)  # list[dict]
    total_count = len(all_tokens)

    # Search (name or symbol)
    q = (request.GET.get("q") or "").strip().lower()
    if q:
        def match(t):
            name = (t.get("name") or "").lower()
            sym  = (t.get("symbol") or "").lower()
            return q in name or q in sym
        tokens = [t for t in all_tokens if match(t)]
    else:
        tokens = all_tokens

    # Paginate
    tokens_per_page = 100
    paginator = Paginator(tokens, tokens_per_page)
    page_number = request.GET.get("page", 1)
    tokens_page = paginator.get_page(page_number)

    return render(request, "tokenomics/base-template.html", {
        "tokens_page": tokens_page,
        "global_market": global_market,
        "current_q": q,
        "total_count": total_count,
        "filtered_count": len(tokens),
    })
