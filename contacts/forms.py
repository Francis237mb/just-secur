"""Formulaires de contact et de demande de devis avec protection anti-spam et validation."""
from django import forms
from django.core.exceptions import ValidationError

from contacts.models import ContactMessage, QuoteRequest
from services.models import Service


class HoneypotModelForm(forms.ModelForm):
    """Formulaire ModelForm intégrant un champ piège invisible contre les robots."""

    website_url = forms.CharField(
        required=False,
        label="Ne pas remplir",
        widget=forms.TextInput(
            attrs={
                "tabindex": "-1",
                "autocomplete": "off",
                "aria-hidden": "true",
                "class": "hp-field",
            }
        ),
    )

    def clean_website_url(self):
        val = self.cleaned_data.get("website_url")
        if val:
            raise ValidationError("Soumission détectée comme automatisée.")
        return ""


class ContactForm(HoneypotModelForm):
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(is_published=True).order_by("display_order", "name"),
        required=False,
        empty_label="Sélectionner un domaine (optionnel)",
        label="Type de service",
    )

    class Meta:
        model = ContactMessage
        fields = ["full_name", "company", "email", "phone", "subject", "service", "message"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Votre nom et prénom", "autocomplete": "name"}),
            "company": forms.TextInput(attrs={"placeholder": "Nom de votre entreprise ou organisation (facultatif)", "autocomplete": "organization"}),
            "email": forms.EmailInput(attrs={"placeholder": "vous@exemple.com", "autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"placeholder": "Numéro de téléphone (facultatif)", "autocomplete": "tel"}),
            "subject": forms.TextInput(attrs={"placeholder": "Objet de votre demande"}),
            "message": forms.Textarea(attrs={"rows": 5, "placeholder": "Précisez votre besoin, vos contraintes ou votre question..."}),
        }


class QuoteRequestForm(HoneypotModelForm):
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(is_published=True).order_by("display_order", "name"),
        required=False,
        empty_label="Choisir un service principal...",
        label="Service souhaité",
    )

    class Meta:
        model = QuoteRequest
        fields = [
            "full_name",
            "company",
            "email",
            "phone",
            "site_city",
            "service",
            "other_service_detail",
            "building_type",
            "need_description",
            "estimated_budget",
            "availability",
            "attachment",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Votre nom et prénom", "autocomplete": "name"}),
            "company": forms.TextInput(attrs={"placeholder": "Entreprise / Administration (facultatif)", "autocomplete": "organization"}),
            "email": forms.EmailInput(attrs={"placeholder": "vous@exemple.com", "autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"placeholder": "Votre numéro de téléphone", "autocomplete": "tel"}),
            "site_city": forms.TextInput(attrs={"placeholder": "Ville ou commune du site à équiper"}),
            "other_service_detail": forms.TextInput(attrs={"placeholder": "Si besoin combiné ou autre prestation (facultatif)"}),
            "need_description": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Décrivez le site, le nombre de zones/accès/caméras souhaité ou le problème à résoudre...",
                }
            ),
            "availability": forms.TextInput(attrs={"placeholder": "Ex. En semaine le matin, ou date souhaitée (facultatif)"}),
            "attachment": forms.ClearableFileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.webp,.doc,.docx"}),
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("service") and not cleaned.get("other_service_detail"):
            self.add_error("service", "Veuillez sélectionner un service souhaité ou préciser votre besoin.")
        return cleaned
