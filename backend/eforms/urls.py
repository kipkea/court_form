from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    FormCategoryViewSet, FormTypeViewSet, FieldSuggestionViewSet,
    VehicleTypeViewSet, VehicleViewSet, DriverViewSet,
    FormSubmissionViewSet, RenderStudioPreviewView, EformsUsersListView
)

router = DefaultRouter()
router.register(r'categories', FormCategoryViewSet, basename='eforms-category')
router.register(r'forms', FormTypeViewSet, basename='eforms-form')
router.register(r'vehicle-types', VehicleTypeViewSet, basename='eforms-vehicle-type')
router.register(r'vehicles', VehicleViewSet, basename='eforms-vehicle')
router.register(r'drivers', DriverViewSet, basename='eforms-driver')
router.register(r'submissions', FormSubmissionViewSet, basename='eforms-submission')

urlpatterns = [
    path('users/', EformsUsersListView.as_view(), name='eforms-users'),
    path('suggestions/', FieldSuggestionViewSet.as_view({'get': 'list', 'post': 'create'}), name='eforms-suggestions'),
    path('render-studio-pdf/', RenderStudioPreviewView.as_view(), name='eforms-render-studio-preview'),
    path('', include(router.urls)),
]
