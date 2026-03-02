"""
IntelliCrime Database Models
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Camera(models.Model):
    """USB Camera model."""
    STATUS_CHOICES = [
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('error', 'Error'),
    ]

    name = models.CharField(max_length=100, default='USB Camera')
    device_index = models.IntegerField(default=0, help_text='OpenCV device index')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='offline')
    last_active = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['device_index']

    def __str__(self):
        return f"{self.name} (Device {self.device_index}) - {self.status}"

    def set_online(self):
        self.status = 'online'
        self.last_active = timezone.now()
        self.save()

    def set_offline(self):
        self.status = 'offline'
        self.save()


class Incident(models.Model):
    """Crime/suspicious activity incident record."""
    INCIDENT_TYPES = [
        ('weapon_detected', '🔴 Weapon Detected'),
        ('knife_detected', '🔴 Knife Detected'),
        ('gun_detected', '🔴 Gun Detected'),
        ('theft_suspected', '🟡 Theft Suspected'),
        ('loitering', '🟠 Loitering Detected'),
        ('unusual_activity', '🟠 Unusual Activity'),
        ('running', '🟠 Running in Restricted Zone'),
        ('after_hours', '🟠 After-Hours Activity'),
        ('suspicious_object', '🟡 Suspicious Object'),
        ('vehicle_detected', '🔵 Vehicle Detected'),
    ]

    SEVERITY_CHOICES = [
        ('critical', 'Critical'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ]

    incident_type = models.CharField(max_length=30, choices=INCIDENT_TYPES)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    confidence_score = models.FloatField(help_text='Detection confidence (0-1)')
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='evidence/images/', null=True, blank=True)
    video_clip = models.FileField(upload_to='evidence/videos/', null=True, blank=True)
    camera = models.ForeignKey(Camera, on_delete=models.SET_NULL, null=True, related_name='incidents')
    timestamp = models.DateTimeField(default=timezone.now)
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_incidents'
    )

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.get_incident_type_display()} - {self.confidence_score:.0%} at {self.timestamp}"

    @property
    def confidence_percent(self):
        return round(self.confidence_score * 100, 1)


class UserProfile(models.Model):
    """Extended user profile with roles."""
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('officer', 'Security Officer'),
        ('viewer', 'Viewer'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='viewer')
    phone = models.CharField(max_length=20, blank=True)
    receive_alerts = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_officer(self):
        return self.role in ('admin', 'officer')


class DetectionMetrics(models.Model):
    """Store detection performance metrics for research."""
    timestamp = models.DateTimeField(auto_now_add=True)
    true_positives = models.IntegerField(default=0)
    false_positives = models.IntegerField(default=0)
    false_negatives = models.IntegerField(default=0)
    detection_latency_ms = models.FloatField(default=0)
    fps = models.FloatField(default=0)
    model_version = models.CharField(max_length=50, default='yolov8n')

    class Meta:
        ordering = ['-timestamp']

    @property
    def precision(self):
        total = self.true_positives + self.false_positives
        return self.true_positives / total if total > 0 else 0

    @property
    def recall(self):
        total = self.true_positives + self.false_negatives
        return self.true_positives / total if total > 0 else 0

    @property
    def f1_score(self):
        p, r = self.precision, self.recall
        return 2 * (p * r) / (p + r) if (p + r) > 0 else 0
