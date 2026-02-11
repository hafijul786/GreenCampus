# Minimal tree_list view to resolve AttributeError
def tree_list(request):
    """Display a list of all trees."""
    trees = Tree.objects.all()
    context = {
        'trees': trees,
    }
    return render(request, 'trees/tree_list.html', context)
from django.http import Http404
# Minimal tree_detail view to resolve AttributeError
def tree_detail(request, pk):
    """Display details for a single tree."""
    try:
        tree = Tree.objects.get(pk=pk)
    except Tree.DoesNotExist:
        raise Http404("Tree does not exist")
    context = {
        'tree': tree,
    }
    return render(request, 'trees/tree_detail.html', context)
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone
from .models import Tree, Location, Organization
# --- Environmental Impact Helper ---
def get_environmental_impact():
    """
    Returns a dict with total CO2, total trees, and average age (years).
    Uses Tree model's methods for calculation.
    """
    trees = Tree.objects.filter(is_alive=True)
    total_trees = trees.count()
    total_co2 = 0.0
    total_age = 0.0
    for tree in trees:
        total_co2 += tree.calculate_co2()
        total_age += tree.age_in_years()
    avg_age = round(total_age / total_trees, 2) if total_trees > 0 else 0.0
    return {
        'total_trees': total_trees,
        'total_co2': round(total_co2, 2),
        'average_age': avg_age,
    }
from .utils import calculate_carbon_offset, calculate_carbon_offset_by_location
from donations.models import Donation

# Home view - landing page
def home_view(request):
    """
    Home page (landing page at /)
    Shows welcome message and links to main features.
    Includes carbon offset metrics from actual tree data.
    """
    # Get basic statistics
    total_trees = Tree.objects.count()
    total_locations = Location.objects.count()
    
    # Get carbon offset data (database-driven)
    carbon_data = calculate_carbon_offset()

    # Calculate total dynamic CO2 offset using new model method
    trees = Tree.objects.all()
    total_dynamic_co2 = 0.0
    for tree in trees:
        try:
            total_dynamic_co2 += tree.get_dynamic_co2()
        except Exception:
            total_dynamic_co2 += 21.0
    total_dynamic_co2 = round(total_dynamic_co2, 2)

    context = {
        'total_trees': total_trees,
        'total_locations': total_locations,
        'carbon_offset': carbon_data,
        'total_dynamic_co2': total_dynamic_co2,
    }
    return render(request, 'home.html', context)


# Public view - anyone can see trees planted
def public_view(request):
    """
    Public page showing all trees planted with donor information.
    Anyone can view this page without logging in.
    Includes environmental impact metrics.
    """
    trees = Tree.objects.all().select_related('location')
    locations = Location.objects.all()
    
    # Filter by location if provided
    location_id = request.GET.get('location')
    if location_id:
        trees = trees.filter(location_id=location_id)
    
    # Get statistics
    total_trees = Tree.objects.count()
    total_locations = Location.objects.count()
    
    # Get carbon offset data (database-driven)
    carbon_data = calculate_carbon_offset()
    
    context = {
        'trees': trees,
        'locations': locations,
        'total_trees': total_trees,
        'total_locations': total_locations,
        'carbon_offset': carbon_data,
    }
    return render(request, 'trees/public_view.html', context)


# Dashboard view - only for logged-in users
@login_required
def dashboard(request):
    """
    Main dashboard showing statistics and recent activities.
    Different views based on user role.
    """
    user = request.user
    
    # Get statistics
    total_trees = Tree.objects.count()
    total_locations = Location.objects.count()
    total_donors = Donation.objects.values('donor_name').distinct().count()
    
    # Recent trees
    recent_trees = Tree.objects.all()[:5]
    
    # Get locations with tree counts
    locations = Location.objects.annotate(tree_count=Count('trees'))
    
    context = {
        'total_trees': total_trees,
        'total_locations': total_locations,
        'total_donors': total_donors,
        'recent_trees': recent_trees,
        'locations': locations,
        'user_role': user.get_role_display() if hasattr(user, 'role') else 'User',
    }
    return render(request, 'trees/dashboard.html', context)


# Tree management - admin only
@login_required
def add_tree(request):
    """
    Admin function: Add a new tree.
    Only admins can add trees directly.
    """
    # Check if user is admin
    if not hasattr(request.user, 'is_admin_user') or not request.user.is_admin_user():
        messages.error(request, 'You do not have permission to add trees!')
        return redirect('trees:dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        species = request.POST.get('species')
        donor_name = request.POST.get('donor_name')
        location_id = request.POST.get('location')
        date_planted = request.POST.get('date_planted')
        description = request.POST.get('description')
        photo = request.FILES.get('photo')
        
        try:
            tree = Tree.objects.create(
                name=name,
                species=species,
                donor_name=donor_name,
                location_id=location_id,
                date_planted=date_planted,
                description=description,
                photo=photo,
            )
            messages.success(request, f'Tree "{name}" added successfully!')
            return redirect('trees:dashboard')
        except Exception as e:
            messages.error(request, f'Error adding tree: {str(e)}')
    
    locations = Location.objects.all()
    context = {
        'locations': locations,
    }
    return render(request, 'trees/add_tree.html', context)


# View all trees

@login_required
def dashboard(request):
    """
    Main dashboard showing statistics and recent activities.
    Includes dynamic environmental impact calculation.
    """
    user = request.user
    # Get statistics
    total_locations = Location.objects.count()
    total_donors = Donation.objects.values('donor_name').distinct().count()
    recent_trees = Tree.objects.all()[:5]
    locations = Location.objects.annotate(tree_count=Count('trees'))

    # Dynamic environmental impact
    env_impact = get_environmental_impact()

    context = {
        'total_trees': env_impact['total_trees'],
        'total_locations': total_locations,
        'total_donors': total_donors,
        'recent_trees': recent_trees,
        'locations': locations,
        'user_role': user.get_role_display() if hasattr(user, 'role') else 'User',
        'total_co2': env_impact['total_co2'],
        'average_age': env_impact['average_age'],
    }
    return render(request, 'trees/dashboard.html', context)
    # This page is accessed via:
    # - Direct URL: /trees/tree/<id>/
    # - QR code scan from location/tree labels
    tree = get_object_or_404(Tree, pk=pk)
    
    # Generate QR code for this tree (for display purposes)
    qr_code_path = tree.generate_qr_code()
    
    context = {
        'tree': tree,
        'qr_code': qr_code_path,
        'location': tree.location,
    }
    return render(request, 'trees/tree_detail.html', context)


# Location-wise analytics report - ADMIN ONLY
@login_required
def location_report(request):
    """
    Location-wise analytics dashboard for admin users.
    Shows tree count and donation count grouped by location.
    
    This page is protected - login required.
    URL: /trees/report/
    """
    # Get all locations
    locations = Location.objects.all()
    
    # Build report data
    report_data = []
    for location in locations:
        # Count trees at this location
        trees_count = location.trees.count()
        
        # Count donations to this location (from donations app)
        donations_count = Donation.objects.filter(location=location).count()
        
        # Add to report
        report_data.append({
            'location': location,
            'trees_count': trees_count,
            'donations_count': donations_count,
        })
    
    # Calculate totals for summary
    total_locations = len(report_data)
    total_trees = sum(item['trees_count'] for item in report_data)
    total_donations = sum(item['donations_count'] for item in report_data)
    
    context = {
        'report_data': report_data,
        'total_locations': total_locations,
        'total_trees': total_trees,
        'total_donations': total_donations,
    }
    return render(request, 'trees/location_report.html', context)


# View all locations with map
def location_list(request):
    """
    Show all locations with basic information.
    Public view - anyone can view locations.
    """
    locations = Location.objects.all()
    
    context = {
        'locations': locations,
        'total_locations': locations.count(),
    }
    return render(request, 'trees/location_list.html', context)


# View single location with map
def location_detail(request, pk):
    """
    Show a single location with map display and QR code.
    Shows location on map using OpenStreetMap + Leaflet.
    Includes carbon offset metrics for the location.
    """
    location = get_object_or_404(Location, pk=pk)
    
    # Get trees planted at this location
    trees = location.trees.all()
    
    # Generate QR code for this location
    qr_code_path = location.generate_qr_code()
    
    # Get carbon offset data for this location (database-driven)
    location_carbon = calculate_carbon_offset_by_location(pk)
    
    context = {
        'location': location,
        'trees': trees,
        'trees_count': trees.count(),
        'has_coordinates': location.latitude is not None and location.longitude is not None,
        'qr_code': qr_code_path,  # Path to QR code image
        'carbon_offset': location_carbon,
    }
    return render(request, 'trees/location_detail.html', context)


# Print QR code view
def print_qr_code(request, pk):
    """
    Print-friendly page for QR code.
    Shows QR code in a format optimized for printing on paper.
    """
    location = get_object_or_404(Location, pk=pk)
    
    # Generate QR code for this location
    qr_code_path = location.generate_qr_code()
    
    context = {
        'location': location,
        'qr_code': qr_code_path,
    }
    return render(request, 'trees/print_qr_code.html', context)


# Location Dashboard - Admin analytics
@login_required
def location_dashboard(request):
    # Location-wise analytics dashboard for admin users.
    # Shows location names with tree and donation counts.
    # Includes carbon offset metrics per location.
    # This page is protected - login required.
    # URL: /trees/location-dashboard/
    # Get all locations with their tree and donation counts
    locations = Location.objects.all()
    
    # Build dashboard data
    dashboard_data = []
    for location in locations:
        tree_count = location.trees.count()
        donation_count = Donation.objects.filter(
            location=location,
            status__in=['approved', 'completed']
        ).count()
        
        # Get carbon offset for this location (database-driven)
        location_carbon = calculate_carbon_offset_by_location(location.id)
        
        dashboard_data.append({
            'location': location,
            'tree_count': tree_count,
            'donation_count': donation_count,
            'carbon_offset': location_carbon,
        })
    
    # Get global carbon offset metrics
    global_carbon = calculate_carbon_offset()
    
    context = {
        'dashboard_data': dashboard_data,
        'total_locations': len(dashboard_data),
        'global_carbon_offset': global_carbon,
    }
    return render(request, 'trees/location_dashboard.html', context)
