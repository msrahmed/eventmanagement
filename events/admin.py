from django.contrib import admin
from .models import Event, EventFormField, Registration

class EventFormFieldInline(admin.TabularInline):
    model = EventFormField
    extra = 1

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'date')
    inlines = [EventFormFieldInline]

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('event', 'preferred_center', 'registered_at')
