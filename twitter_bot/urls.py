# twitter/urls.py
from django.urls import path
from . import views

app_name = "twitter"

urlpatterns = [
    path("dashboard/", views.twitter_dashboard, name="dashboard"),

    # Bot panel (view + edit)
    path("bot/<int:bot_id>/details-panel/", views.bot_details_panel, name="bot_details_panel"),

    # Bot (container) page
    # path("bot/<int:bot_id>", views.get_twitter_bot_details, name="get-twitter-bot-details"),

    # Tweet list (HTMX)
    path("bot/<int:bot_id>/tweets/", views.paginated_tweet_list, name="paginated_tweet_list"),

    # Prompt cards / editing (keep as-is if you use them elsewhere)
    path("bot/prompt/<int:pk>/edit/",   views.edit_bot_prompt,    name="edit_bot_prompt"),
    path("bot/prompt/<int:pk>/view/",   views.get_bot_prompt_card, name="get_bot_prompt_card"),

    # Generate / publish tweets
    path("bot/<int:pk>/generate-tweet/", views.generate_tweet_view, name="generate_tweet"),
    path("bot/<int:pk>/publish-tweet/",  views.publish_tweet_view,  name="publish_tweet"),

    # Delete tweets from X & Database

    path("tweet/<int:tweet_id>/delete/", views.delete_tweet_view, name="delete_tweet"),

]
