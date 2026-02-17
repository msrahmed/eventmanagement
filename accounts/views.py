from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate, login, logout

from accounts.models import OrganizationUnit
from events.models import Registration, Event

User = get_user_model()


# --------------------------
# Dashboard Redirect
# --------------------------
@login_required
def dashboard_redirect(request):
    user = request.user
    if user.is_superuser:
        return redirect('main_dashboard')
    if user.org_unit:
        return redirect('unit_dashboard')
    return redirect('home')


# --------------------------
# Main Admin Dashboard
# --------------------------
@login_required
def main_dashboard(request):
    if not request.user.is_superuser:
        return redirect('home')

    total_events = Event.objects.count()
    total_registrations = Registration.objects.count()
    total_units = OrganizationUnit.objects.count()
    latest_registrations = Registration.objects.select_related(
        'event', 'preferred_center'
    ).order_by('-registered_at')[:10]

    context = {
        'total_events': total_events,
        'total_registrations': total_registrations,
        'total_units': total_units,
        'latest_registrations': latest_registrations,
    }
    return render(request, 'accounts/main_dashboard.html', context)


# --------------------------
# Unit Admin Dashboard
# --------------------------
@login_required
def unit_dashboard(request):
    user = request.user
    if not user.org_unit or user.is_superuser:
        return redirect('home')

    registrations = Registration.objects.filter(
        preferred_center=user.org_unit
    ).select_related('event').order_by('-registered_at')

    total_registrations = registrations.count()
    # Aggregated stats per event
    event_stats = registrations.values('event__title').annotate(total=Count('id'))

    context = {
        'unit': user.org_unit,
        'registrations': registrations[:10],  # show latest 10
        'total_registrations': total_registrations,
        'event_stats': event_stats,
    }
    return render(request, 'accounts/unit_dashboard.html', context)


# --------------------------
# Registrations Management (Main Admin)
# --------------------------
@login_required
def manage_registrations(request):
    if not request.user.is_superuser:
        return redirect('home')

    # Filters
    selected_event = request.GET.get('event')
    selected_unit = request.GET.get('unit')

    registrations = Registration.objects.all().select_related('event', 'preferred_center')

    if selected_event:
        registrations = registrations.filter(event_id=selected_event)
    if selected_unit:
        registrations = registrations.filter(preferred_center_id=selected_unit)

    # Prepare responses
    for reg in registrations:
        for key, value in reg.responses.items():
            if isinstance(value, str) and value.lower().endswith(('.jpg', '.jpeg', '.png')):
                reg.responses[key] = {"is_image": True, "url": value}
            else:
                reg.responses[key] = {"is_image": False, "text": value}

    # Stats: total registrations per event
    stats = Event.objects.annotate(total=Count('registration'))

    context = {
        'registrations': registrations.order_by('-registered_at'),
        'stats': stats,
        'events': Event.objects.all(),
        'units': OrganizationUnit.objects.all(),
        'selected_event': selected_event,
        'selected_unit': selected_unit,
    }
    return render(request, 'accounts/manage_registrations.html', context)


# --------------------------
# Organization Units CRUD
# --------------------------
@login_required
def manage_units(request):
    if not request.user.is_superuser:
        return redirect('home')

    search = request.GET.get('search', '')
    units = OrganizationUnit.objects.all()
    if search:
        units = units.filter(name__icontains=search)

    return render(request, 'accounts/manage_units.html', {'units': units, 'search': search})


@login_required
def create_unit(request):
    if not request.user.is_superuser:
        return redirect('home')

    if request.method == 'POST':
        name = request.POST.get('name')
        parent_id = request.POST.get('parent')
        admin_id = request.POST.get('admin')

        parent = OrganizationUnit.objects.filter(id=parent_id).first() if parent_id else None
        unit = OrganizationUnit.objects.create(name=name, parent=parent)

        # Assign Unit Admin
        if admin_id:
            user = User.objects.filter(id=admin_id).first()
            if user:
                user.org_unit = unit
                user.save()

        messages.success(request, "Unit created successfully.")
        return redirect('manage_units')

    units = OrganizationUnit.objects.all()
    users = User.objects.filter(org_unit__isnull=True, is_superuser=False)
    return render(request, 'accounts/create_unit.html', {'units': units, 'users': users})


@login_required
def edit_unit(request, unit_id):
    if not request.user.is_superuser:
        return redirect('home')

    unit = get_object_or_404(OrganizationUnit, id=unit_id)

    if request.method == 'POST':
        unit.name = request.POST.get('name')
        parent_id = request.POST.get('parent')
        unit.parent = OrganizationUnit.objects.filter(id=parent_id).first() if parent_id else None
        unit.save()

        # Reset previous admins
        User.objects.filter(org_unit=unit).update(org_unit=None)
        admin_id = request.POST.get('admin')
        if admin_id:
            user = User.objects.filter(id=admin_id).first()
            if user:
                user.org_unit = unit
                user.save()

        messages.success(request, "Unit updated successfully.")
        return redirect('manage_units')

    units = OrganizationUnit.objects.exclude(id=unit.id)
    users = User.objects.filter(Q(org_unit__isnull=True) | Q(org_unit=unit), is_superuser=False)
    return render(request, 'accounts/edit_unit.html', {'unit': unit, 'units': units, 'users': users})


@login_required
def delete_unit(request, unit_id):
    if not request.user.is_superuser:
        return redirect('home')

    OrganizationUnit.objects.filter(id=unit_id).delete()
    messages.success(request, "Unit deleted successfully.")
    return redirect('manage_units')


# --------------------------
# Users CRUD
# --------------------------
@login_required
def manage_users(request):
    if not request.user.is_superuser:
        return redirect('home')

    search = request.GET.get('search', '')
    users = User.objects.all()
    if search:
        users = users.filter(username__icontains=search)

    return render(request, 'accounts/manage_users.html', {'users': users, 'search': search})


@login_required
def create_user(request):
    if not request.user.is_superuser:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        org_unit_id = request.POST.get('org_unit')
        is_superuser = True if request.POST.get('is_superuser') else False

        user = User.objects.create_user(username=username, email=email, password=password, is_superuser=is_superuser)
        if org_unit_id:
            unit = OrganizationUnit.objects.filter(id=org_unit_id).first()
            if unit:
                user.org_unit = unit
                user.save()

        messages.success(request, "User created successfully.")
        return redirect('manage_users')

    units = OrganizationUnit.objects.all()
    return render(request, 'accounts/create_user.html', {'units': units})


@login_required
def edit_user(request, user_id):
    if not request.user.is_superuser:
        return redirect('home')

    user_obj = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        user_obj.username = request.POST.get('username')
        user_obj.email = request.POST.get('email')
        if request.POST.get('password'):
            user_obj.set_password(request.POST.get('password'))

        org_unit_id = request.POST.get('org_unit')
        user_obj.org_unit = OrganizationUnit.objects.filter(id=org_unit_id).first() if org_unit_id else None
        user_obj.is_superuser = True if request.POST.get('is_superuser') else False
        user_obj.save()

        messages.success(request, "User updated successfully.")
        return redirect('manage_users')

    units = OrganizationUnit.objects.all()
    return render(request, 'accounts/edit_user.html', {'user_obj': user_obj, 'units': units})


@login_required
def delete_user(request, user_id):
    if not request.user.is_superuser:
        return redirect('home')

    User.objects.filter(id=user_id).delete()
    messages.success(request, "User deleted successfully.")
    return redirect('manage_users')


# --------------------------
# User Login
# --------------------------
def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)

            # Redirect based on role
            if user.is_superuser:
                return redirect('main_dashboard')
            elif user.org_unit:
                return redirect('unit_dashboard')
            else:
                return redirect('home')
        else:
            messages.error(request, "Invalid username or password")

    return render(request, "registration/login.html")
