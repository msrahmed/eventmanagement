from django.db import models
from accounts.models import OrganizationUnit
from django.utils import timezone

class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    image = models.ImageField(upload_to='events/',null=True,blank=True)
    date = models.DateTimeField()
    units = models.ManyToManyField(OrganizationUnit,blank=True,related_name='events')

    def __str__(self):
        return self.title

FIELD_TYPE_CHOICES = (
('text','Text'),
('email','Email'),
('date','Date'),
('number','Number'),
('long_text','Long Text'),
('select','Drop Down / Select'),
('file','File / Image'),
)

class EventFormField(models.Model):
    event = models.ForeignKey(Event, related_name='form_fields',on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    field_type = models.CharField(max_length=20,choices=FIELD_TYPE_CHOICES,)
    required = models.BooleanField(default=True)
    options = models.TextField(blank=True,null=True,help_text="Comma-seperated options for drop down/select")
    order = models.IntegerField(default=0)  # optional, for custom order

    class Meta:
        ordering = ['order', 'name']  # first by 'order', then by 'name'

    def __str__(self):
        return f"{self.event.title} - {self.name}"

class Registration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    preferred_center = models.ForeignKey(OrganizationUnit, null=True,blank=True,on_delete=models.CASCADE)
    responses = models.JSONField()
    registered_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.event.title} - {self.registered_at.strftime('%Y-%m-%d')}"

