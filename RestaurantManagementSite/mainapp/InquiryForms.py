from django import forms
from .models import Store


class InquiryForm(forms.Form):

    firstName = forms.CharField(
        label="First Name",
        max_length=30
    )

    lastName = forms.CharField(
        label="Last Name",
        max_length=30
    )

    phoneNumber = forms.RegexField(
        label="Phone Number",
        regex=r"^[0-9+(). -]+$",
        max_length=20
    )

    email = forms.EmailField(
        label="Email",
        max_length=50
    )

    store = forms.ModelChoiceField(
        label="Store Location",
        queryset=Store.objects.all(),
        empty_label="Select a location"
    )

    inquiryDate = forms.DateField(
        label="Requested Event Date",
        widget=forms.DateInput(attrs={"type": "date"})
    )

    inquiryTime = forms.TimeField(
        label="Requested Event Time",
        widget=forms.TimeInput(attrs={"type": "time"})
    )

    description = forms.CharField(
        label="Inquiry Details",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["store"].label_from_instance = (
            lambda store: store.address
        )

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"