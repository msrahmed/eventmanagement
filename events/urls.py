from django.urls import path
from . import views

urlpatterns = [
    path('registrations/', views.manage_registrations, name='manage_registrations'),
    path('registrations/export/', views.export_registrations_excel, name='export_registrations_excel'),

    path('', views.home, name='home'),
    path('register/<int:event_id>/', views.register_event, name='register_event'),
    path('success/<int:event_id>/', views.registration_success, name='registration_success'),

    # Event CRUD
    path('dashboard/events/', views.manage_events, name='manage_events'),
    path('dashboard/events/create/', views.create_event, name='create_event'),
    path('dashboard/events/edit/<int:event_id>/', views.edit_event, name='edit_event'),
    path('dashboard/events/delete/<int:event_id>/', views.delete_event, name='delete_event'),

    # Form Fields CRUD
    path('dashboard/events/<int:event_id>/fields/', views.manage_form_fields, name='manage_form_fields'),
    path('dashboard/events/<int:event_id>/fields/create/', views.create_form_field, name='create_form_field'),
    path('dashboard/fields/edit/<int:field_id>/', views.edit_form_field, name='edit_form_field'),
    path('dashboard/fields/delete/<int:field_id>/', views.delete_form_field, name='delete_form_field'),
]
