from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.http import HttpResponse
from django.core.files.storage import default_storage
from django.conf import settings

from events.models import Event, EventFormField, Registration
from accounts.models import OrganizationUnit

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
import datetime
import os


# --------------------------
# Public Pages
# --------------------------
def home(request):
    events = Event.objects.all().order_by('-date')
    return render(request, 'events/home.html', {'events': events})


def register_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    form_fields = event.form_fields.all()
    units = OrganizationUnit.objects.all()

    # Split options for select fields
    for field in form_fields:
        if field.field_type == 'select':
            field.option_list = [opt.strip() for opt in field.options.split(',')] if field.options else []

    if request.method == 'POST':
        responses = {}
        for field in form_fields:
            key = f'field_{field.id}'
            if field.field_type == 'file':
                uploaded_file = request.FILES.get(key)
                if uploaded_file:
                    path = default_storage.save(f"registrations/{uploaded_file.name}", uploaded_file)
                    responses[field.name] = path
                elif field.required:
                    messages.error(request, f"{field.name} is required.")
                    return redirect(request.path)
            else:
                value = request.POST.get(key, "").strip()
                if field.required and not value:
                    messages.error(request, f"{field.name} is required.")
                    return redirect(request.path)
                responses[field.name] = value

        preferred_center_id = request.POST.get('preferred_center')
        preferred_center = get_object_or_404(OrganizationUnit, id=preferred_center_id) if preferred_center_id else None

        Registration.objects.create(
            event=event,
            preferred_center=preferred_center,
            responses=responses
        )
        messages.success(request, f"Registered successfully for '{event.title}'!")
        return redirect('registration_success', event_id=event.id)

    return render(request, 'events/register.html', {
        'event': event,
        'form_fields': form_fields,
        'units': units
    })


def registration_success(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    return render(request, 'events/success.html', {'event': event})


# --------------------------
# Event CRUD (Admin)
# --------------------------
@login_required
def manage_events(request):
    if not request.user.is_superuser:
        return redirect('home')

    search = request.GET.get('search', '')
    events = Event.objects.all()
    if search:
        events = events.filter(Q(title__icontains=search))

    return render(request, 'events/manage_events.html', {'events': events, 'search': search})


@login_required
def create_event(request):
    if not request.user.is_superuser:
        return redirect('home')

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        date = request.POST.get('date')
        image = request.FILES.get('image')

        event = Event.objects.create(
            title=title,
            description=description,
            date=date,
            image=image
        )

        # Create dynamic form fields
        names = request.POST.getlist('field_name[]')
        types = request.POST.getlist('field_type[]')
        requireds = request.POST.getlist('field_required[]')
        options_list = request.POST.getlist('field_options[]')

        for i, name in enumerate(names):
            ftype = types[i] if i < len(types) else 'text'
            required = i < len(requireds)  # This is correct for checkboxes

            # IMPORTANT FIX: Only save options if field type is 'select'
            # Otherwise, save empty string
            options = ''
            if ftype == 'select':
                # Make sure we have options for this index and it's not empty
                if i < len(options_list) and options_list[i]:
                    options = options_list[i]
                else:
                    # Log or handle missing options for select fields
                    print(f"Warning: Select field '{name}' has no options defined")

            EventFormField.objects.create(
                event=event,
                name=name,
                field_type=ftype,
                required=required,
                options=options,  # This will be empty for non-select fields
                order=i
            )

        messages.success(request, "Event created successfully!")
        return redirect('manage_events')

    return render(request, 'events/create_event.html')


@login_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    form_fields = event.form_fields.all()

    if request.method == 'POST':
        event.title = request.POST.get('title')
        event.description = request.POST.get('description')
        event.date = request.POST.get('date')

        if request.FILES.get('image'):
            event.image = request.FILES.get('image')

        event.save()

        # Remove old fields
        event.form_fields.all().delete()

        names = request.POST.getlist('field_name[]')
        types = request.POST.getlist('field_type[]')
        options_list = request.POST.getlist('field_options[]')

        for i in range(len(names)):
            required = request.POST.get(f'field_required_{i}') == 'on'

            EventFormField.objects.create(
                event=event,
                name=names[i],
                field_type=types[i] if i < len(types) else 'text',
                required=required,
                options=options_list[i] if i < len(options_list) else '',
                order=i
            )

        messages.success(request, "Event updated successfully!")
        return redirect('manage_events')

    return render(request, 'events/edit_event.html', {
        'event': event,
        'form_fields': form_fields
    })



@login_required
def delete_event(request, event_id):
    if not request.user.is_superuser:
        return redirect('home')

    Event.objects.filter(id=event_id).delete()
    messages.success(request, "Event deleted successfully.")
    return redirect('manage_events')


# --------------------------
# Form Fields CRUD
# --------------------------
@login_required
def create_form_field(request, event_id):
    if not request.user.is_superuser:
        return redirect('home')

    event = get_object_or_404(Event, id=event_id)

    if request.method == "POST":
        name = request.POST.get("name")
        field_type = request.POST.get("field_type")
        required = True if request.POST.get("required") else False
        options = request.POST.get("options", "")

        EventFormField.objects.create(
            event=event,
            name=name,
            field_type=field_type,
            required=required,
            options=options,
            order=event.form_fields.count()
        )
        messages.success(request, "Field added successfully!")
        return redirect('edit_event', event_id=event.id)

    return render(request, "events/create_form_field.html", {"event": event})


@login_required
def edit_form_field(request, field_id):
    if not request.user.is_superuser:
        return redirect('home')

    field = get_object_or_404(EventFormField, id=field_id)

    if request.method == 'POST':
        field.name = request.POST.get('name')
        field.field_type = request.POST.get('field_type')
        field.required = True if request.POST.get('required') else False
        field.options = request.POST.get('options', '')
        field.save()
        messages.success(request, "Form field updated successfully.")
        return redirect('edit_event', event_id=field.event.id)

    return render(request, 'events/edit_form_field.html', {'field': field})


@login_required
def delete_form_field(request, field_id):
    if not request.user.is_superuser:
        return redirect('home')

    field = get_object_or_404(EventFormField, id=field_id)
    event_id = field.event.id
    field.delete()
    messages.success(request, "Form field deleted successfully.")
    return redirect('edit_event', event_id=event_id)


# --------------------------
# Registrations & Excel Export
# --------------------------
@login_required
def manage_registrations(request):
    if not request.user.is_superuser:
        return redirect('home')

    registrations = Registration.objects.all().select_related('event', 'preferred_center')

    # Filters
    selected_event = request.GET.get('event')
    selected_unit = request.GET.get('unit')
    if selected_event:
        registrations = registrations.filter(event_id=selected_event)
    if selected_unit:
        registrations = registrations.filter(preferred_center_id=selected_unit)

    # Stats: total registrations per event
    stats = Event.objects.annotate(total=Count('registration'))

    return render(request, 'events/manage_registrations.html', {
        'registrations': registrations,
        'stats': stats,
        'events': Event.objects.all(),
        'units': OrganizationUnit.objects.all(),
        'selected_event': selected_event,
        'selected_unit': selected_unit,
    })

@login_required
def manage_form_fields(request, event_id):
    if not request.user.is_superuser:
        return redirect('home')

    event = get_object_or_404(Event, id=event_id)
    fields = event.form_fields.all().order_by('order')  # keep the order consistent

    return render(request, 'events/manage_form_fields.html', {
        'event': event,
        'fields': fields
    })


@login_required
def export_registrations_excel(request):
    if request.user.is_superuser:
        registrations = Registration.objects.all()
    else:
        registrations = Registration.objects.filter(preferred_center=request.user.org_unit)

    event_id = request.GET.get('event')
    unit_id = request.GET.get('unit')

    if event_id and event_id.isdigit():
        registrations = registrations.filter(event_id=int(event_id))
    if unit_id and unit_id.isdigit():
        registrations = registrations.filter(preferred_center_id=int(unit_id))

    events = Event.objects.filter(id__in=registrations.values_list('event_id', flat=True).distinct())

    wb = Workbook()
    wb.remove(wb.active)

    for event in events:
        event_regs = registrations.filter(event=event)
        sheet_name = event.title[:31]
        ws = wb.create_sheet(title=sheet_name)

        # Dynamic fields
        all_fields = set()
        for reg in event_regs:
            if reg.responses:
                all_fields.update(reg.responses.keys())
        all_fields = list(all_fields)

        headers = ['Preferred Unit', 'Registered At'] + all_fields
        ws.append(headers)

        row_index = 2
        for reg in event_regs:
            col_index = 1
            ws.cell(row=row_index, column=col_index, value=reg.preferred_center.name if reg.preferred_center else '')
            col_index += 1
            ws.cell(row=row_index, column=col_index, value=reg.registered_at.strftime('%Y-%m-%d %H:%M'))
            col_index += 1

            for field in all_fields:
                value = reg.responses.get(field) if reg.responses else ''
                if isinstance(value, dict) and value.get('is_image'):
                    image_path = os.path.join(settings.MEDIA_ROOT, value.get('url', ''))
                    if os.path.exists(image_path):
                        img = XLImage(image_path)
                        img.width = 80
                        img.height = 80
                        ws.add_image(img, ws.cell(row=row_index, column=col_index).coordinate)
                        ws.row_dimensions[row_index].height = 65
                        ws.column_dimensions[ws.cell(row=1, column=col_index).column_letter].width = 18
                    else:
                        ws.cell(row=row_index, column=col_index, value="Image not found")
                else:
                    ws.cell(row=row_index, column=col_index, value=value)
                col_index += 1
            row_index += 1

        for column_cells in ws.columns:
            length = max(len(str(cell.value)) if cell.value else 0 for cell in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = min(length + 2, 40)

    if not wb.sheetnames:
        ws = wb.create_sheet(title="No Data")
        ws.append(["No registrations available"])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    filename = f"registrations_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename={filename}'
    wb.save(response)
    return response
