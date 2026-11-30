"""Sitemaps XML pour le référencement naturel de JUST SECUR."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from projects.models import Project
from sectors.models import Sector
from services.models import Service


class StaticPagesSitemap(Sitemap):
    priority = 0.8
    changefreq = "weekly"

    def items(self):
        return [
            "core:home",
            "about:about",
            "services:list",
            "projects:list",
            "sectors:list",
            "contacts:contact",
            "contacts:quote",
            "faq:list",
            "core:legal",
            "core:privacy",
        ]

    def location(self, item):
        return reverse(item)


class ServiceSitemap(Sitemap):
    priority = 0.9
    changefreq = "monthly"

    def items(self):
        return Service.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


class ProjectSitemap(Sitemap):
    priority = 0.7
    changefreq = "monthly"

    def items(self):
        return Project.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


class SectorSitemap(Sitemap):
    priority = 0.7
    changefreq = "monthly"

    def items(self):
        return Sector.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at
