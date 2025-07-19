from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Article

class ArticlesSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8
    protocol = 'https'
 
    def items(self):
        return Article.objects.all()
    
    def lastmod(self, obj):
        return obj.created_at
    # Create the url on sitemap
    def location(self, obj):
        return '/article/%s' % obj.slug

class StaticSitemap(Sitemap):
	priority = 0.5
	changefreq = 'daily'
	protocol = 'https'

	def items(self):
		return ['home_page']   

	def location(self, item):
		return reverse(item)

