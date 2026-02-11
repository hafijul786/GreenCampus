from django.contrib import admin
from .models import Organization, Location, Tree


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    """Admin interface for Organization"""
    list_display = ('name', 'email', 'created_at')
    search_fields = ('name', 'email')
    readonly_fields = ('created_at',)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    """Admin interface for Location"""
    list_display = ('name', 'location_type', 'organization', 'tree_count')
    list_filter = ('location_type', 'organization')
    search_fields = ('name', 'address')
    readonly_fields = ('created_at',)


@admin.register(Tree)
class TreeAdmin(admin.ModelAdmin):
    """Admin interface for Tree"""
    list_display = ('name', 'donor_name', 'location', 'planted_date', 'status')
    list_filter = ('status', 'location', 'planted_date')
    search_fields = ('name', 'donor_name', 'species')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Tree Information', {
            'fields': ('name', 'species', 'description', 'photo')
        }),
        ('Donor Information', {
            'fields': ('donor_name',)
        }),
        ('Location', {
            'fields': ('location',)
        }),
        ('Status & Dates', {
            'fields': ('status', 'planted_date', 'created_at', 'updated_at')
        }),
    )
