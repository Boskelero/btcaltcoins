from django.shortcuts import render, redirect, get_object_or_404
from articles.models import Article, Category
from django.contrib import messages


from .tokenData import fetch_cryptorank_data, fetch_global_market


from django.core.paginator import Paginator


def tokenomics_dashboard(request):
    data = fetch_cryptorank_data()
    global_market = fetch_global_market()
    # Pretty-print the JSON response for logging purposes
    # pretty_json = json.dumps(global_market, indent=4)
    # print('Data: ', pretty_json)
    all_tokens = fetch_cryptorank_data(total_tokens=500)
    # Number of tokens to display per page
    tokens_per_page = 100
    # Create a Paginator object
    paginator = Paginator(all_tokens, tokens_per_page)
    # Get the page number from the request
    page_number = request.GET.get('page', 1)
    # Get the tokens for the current page
    tokens_page = paginator.get_page(page_number)
    context = {
        'tokens_page':tokens_page,
        'global_market':global_market
    }
    return render(request, 'tokenomics-base-template.html', context)
