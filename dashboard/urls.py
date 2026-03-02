"""Dashboard URL routes."""
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard, name='index'),
    path('incidents/', views.incidents_view, name='incidents'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('camera/feed/', views.video_feed, name='video_feed'),
    path('camera/snapshot/', views.camera_snapshot, name='camera_snapshot'),
    path('camera/start/', views.start_camera, name='start_camera'),
    path('camera/stop/', views.stop_camera, name='stop_camera'),
    path('camera/toggle-detection/', views.toggle_detection, name='toggle_detection'),
]
