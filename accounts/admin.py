from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import User, OrganizationUnit

# Register custom User with all default fields
@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    # Add org_unit field to admin
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('Organization', {'fields': ('org_unit',)}),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_superuser', 'org_unit')

# Register OrganizationUnit
@admin.register(OrganizationUnit)
class OrganizationUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent')
