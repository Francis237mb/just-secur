"""Administration des réalisations avec import multiple et réordonnancement glisser-déposer."""
from django import forms
from django.contrib import admin, messages

from core.admin_mixins import DemoContentAdminMixin, ImagePreviewAdminMixin, PublishActionMixin
from core.admin_site import justsecur_admin_site
from core.utils.images import validate_uploaded_image
from projects.models import Project, ProjectCategory, ProjectImage


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"accept": "image/*", "multiple": True}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            files = [single_file_clean(d, initial) for d in data if d]
        elif data:
            files = [single_file_clean(data, initial)]
        else:
            files = []
        for f in files:
            validate_uploaded_image(f)
        return files


class ProjectAdminForm(forms.ModelForm):
    bulk_gallery_images = MultipleImageField(
        label="Importer plusieurs photos de galerie d'un coup",
        required=False,
        help_text=(
            "Sélectionnez une ou plusieurs photos depuis votre téléphone ou ordinateur "
            "pour les ajouter automatiquement à la galerie de cette réalisation."
        ),
    )

    class Meta:
        model = Project
        fields = "__all__"


class ProjectImageInline(ImagePreviewAdminMixin, admin.TabularInline):
    model = ProjectImage
    image_field_name = "image"
    extra = 1
    fields = ("display_order", "image_thumbnail", "image", "caption")
    readonly_fields = ("image_thumbnail",)
    classes = ("js-sortable-inline",)


@admin.register(ProjectCategory, site=justsecur_admin_site)
class ProjectCategoryAdmin(PublishActionMixin, admin.ModelAdmin):
    list_display = ("name", "slug", "display_order", "is_published")
    list_editable = ("display_order", "is_published")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Project, site=justsecur_admin_site)
class ProjectAdmin(PublishActionMixin, DemoContentAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    form = ProjectAdminForm
    image_field_name = "main_image"
    list_display = (
        "image_thumbnail",
        "title",
        "category",
        "location",
        "is_featured",
        "display_order",
        "is_published",
        "demo_badge",
    )
    list_editable = ("is_featured", "display_order", "is_published")
    list_filter = ("is_published", "is_featured", "is_demo", "category")
    search_fields = ("title", "prestation_type", "location", "description")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("image_preview_large",)
    inlines = [ProjectImageInline]
    fieldsets = (
        (
            "Informations de la réalisation",
            {
                "fields": (
                    "title",
                    "slug",
                    ("category", "service"),
                    "prestation_type",
                    ("location", "completion_date"),
                    "short_summary",
                    "description",
                )
            },
        ),
        (
            "Photo principale & Import multiple de galerie",
            {
                "fields": (
                    "main_image",
                    "image_preview_large",
                    "main_image_alt",
                    "bulk_gallery_images",
                )
            },
        ),
        (
            "Publication & Mise en avant",
            {"fields": ("is_featured", "is_published", "display_order", "is_demo")},
        ),
        (
            "Référencement (SEO)",
            {"fields": ("meta_title", "meta_description", "og_image"), "classes": ("collapse",)},
        ),
    )

    class Media:
        js = ("admin/js/justsecur_admin.js",)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        uploaded_files = form.cleaned_data.get("bulk_gallery_images") or []
        if uploaded_files:
            current_max = obj.gallery_images.count()
            for idx, img_file in enumerate(uploaded_files, start=current_max + 1):
                ProjectImage.objects.create(project=obj, image=img_file, display_order=idx)
            messages.success(
                request,
                f"{len(uploaded_files)} photo(s) ajoutée(s) et optimisée(s) dans la galerie.",
            )
