from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
import os

# Safe import of qrcode library
try:
    import qrcode
    from PIL import Image
    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False

# Organization model
class Organization(models.Model):
    """
    Represents an organization (university, NGO, etc.)
    For simplicity, we'll have one main organization.
    """
    name = models.CharField(
        max_length=200,
        unique=True,
        help_text="Name of the organization"
    )
    description = models.TextField(
        blank=True,
        help_text="Description of the organization"
    )
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    website = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'
    
    def __str__(self):
        return self.name


# Location model
class Location(models.Model):
    """
    Represents a location where trees are planted.
    Examples: Main Campus, Sports Field, Park, Roadside, etc.
    """
    
    LOCATION_TYPE_CHOICES = [
        ('campus', 'Campus'),
        ('park', 'Public Park'),
        ('roadside', 'Roadside'),
        ('community', 'Community Area'),
        ('nursery', 'Tree Nursery'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(
        max_length=200,
        help_text="Name of the location (e.g., Main Campus, Central Park)"
    )
    location_type = models.CharField(
        max_length=20,
        choices=LOCATION_TYPE_CHOICES,
        default='campus',
        help_text="Type of location"
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='locations'
    )
    address = models.TextField(
        blank=True,
        help_text="Complete address of the location"
    )
    latitude = models.FloatField(
        blank=True,
        null=True,
        help_text="GPS latitude"
    )
    longitude = models.FloatField(
        blank=True,
        null=True,
        help_text="GPS longitude"
    )
    description = models.TextField(
        blank=True,
        help_text="Additional description"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Location'
        verbose_name_plural = 'Locations'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_location_type_display()})"
    
    def save(self, *args, **kwargs):
        """
        Override save method to automatically generate QR code.
        Called whenever a Location is created or updated.
        """
        # Save the location first (so it has an ID for the QR code URL)
        super().save(*args, **kwargs)
        
        # Automatically generate QR code after saving
        try:
            self.generate_qr_code()
        except Exception as e:
            # Silently fail - QR code is optional
            print(f"INFO: QR code auto-generation skipped - {str(e)}")
    
    def tree_count(self):
        """Get total trees planted at this location"""
        return self.trees.count()
    
    def generate_qr_code(self):
        """
        Generate a QR code for this location.
        Returns the relative path to the QR code image.
        Returns None if qrcode library is not installed.
        
        REQUIRED LIBRARIES:
        - qrcode[pil] - Install with: pip install qrcode[pil]
        - Pillow - Usually installed as dependency of qrcode[pil]
        """
        # Check if qrcode library is available
        if not QRCODE_AVAILABLE:
            print("WARNING: QR code generation failed.")
            print("SOLUTION: qrcode library is not installed.")
            print("Please run this command in your terminal:")
            print("  pip install qrcode[pil]")
            print("\nNote: If you are using a virtual environment, activate it first:")
            print("  For Windows: venv\\Scripts\\activate")
            print("  For Mac/Linux: source venv/bin/activate")
            return None
        
        try:
            from django.conf import settings
            
            # Build the full URL for the location detail page
            # For local development, use a simple format
            qr_url = f"http://127.0.0.1:8000/trees/location/{self.id}/"
            
            # Create QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_url)
            qr.make(fit=True)
            
            # Create image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Create media directory if it doesn't exist
            qr_dir = os.path.join(settings.MEDIA_ROOT, 'qrcodes')
            os.makedirs(qr_dir, exist_ok=True)
            
            # Save image
            qr_filename = f"location_{self.id}_qr.png"
            qr_path = os.path.join(qr_dir, qr_filename)
            img.save(qr_path)
            
            # Return relative path for use in templates
            return f"qrcodes/{qr_filename}"
        
        except Exception as e:
            # Other errors (file system, Pillow issues, etc.)
            print(f"ERROR: QR code generation failed - {str(e)}")
            print("This might be due to a missing or incompatible Pillow library.")
            print("Please ensure both libraries are installed correctly:")
            print("  pip install qrcode[pil] --upgrade")
            return None


# Tree model
class Tree(models.Model):
    TREE_TYPE_CHOICES = [
        ('small', 'Small'),
        ('medium', 'Medium'),
        ('large', 'Large'),
    ]

    tree_type = models.CharField(
        max_length=10,
        choices=TREE_TYPE_CHOICES,
        default='medium',
        help_text="Type/size of the tree (affects CO2 calculation)"
    )

    survival_rate = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.0)],
        help_text="Expected survival rate (0-1) for this tree"
    )

    date_planted = models.DateField(
        default=timezone.now,
        help_text="Date the tree was planted"
    )
    """
    Represents a single tree planted through the platform.
    Stores information about the tree, where it was planted, and who donated it.
    """
    
    # Tree type choices
    TREE_TYPE_CHOICES = [
        ('neem', 'Neem'),
        ('mango', 'Mango'),
        ('peepal', 'Peepal'),
        ('banyan', 'Banyan'),
        ('other', 'Other'),
    ]

    # Basic information
    name = models.CharField(
        max_length=200,
        help_text="Common name of the tree (e.g., Neem, Banyan)"
    )
    tree_type = models.CharField(
        max_length=20,
        choices=TREE_TYPE_CHOICES,
        default='other',
        help_text="Type of tree (for CO2 calculation)"
    )
    species = models.CharField(
        max_length=200,
        blank=True,
        help_text="Scientific name or species (optional)"
    )
    description = models.TextField(
        blank=True,
        help_text="Additional details about the tree"
    )

    # Donor information
    donor_name = models.CharField(
        max_length=200,
        help_text="Name of the person/organization who donated/planted the tree"
    )

    # Location
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        related_name='trees',
        help_text="Where the tree was planted"
    )

    # Photo
    photo = models.ImageField(
        upload_to='trees/%Y/%m/',
        blank=True,
        null=True,
        help_text="Photo of the planted tree"
    )

    # Dates
    # For compatibility with requirements, add planted_date alias if not present
    planted_date = models.DateField(
        default=timezone.now,
        help_text="Date when the tree was planted"
    )
    # planting_date is deprecated; use planted_date instead
    # survival_rate field (override default if needed)
    survival_rate = models.FloatField(
        default=0.85,
        validators=[MinValueValidator(0.0)],
        help_text="Expected survival rate (0-1) for this tree"
    )
    def age_in_years(self):
        """
        Returns the age of the tree in years (int, min 1).
        """
        from datetime import date
        planted = self.date_planted or getattr(self, 'planted_date', None)
        if not planted:
            return 1
        today = date.today()
        age = (today - planted).days // 365
        return max(1, age)

    def get_base_co2(self):
        """
        Returns the base CO2 value for this tree based on type/size.
        """
        mapping = {'small': 18, 'medium': 21, 'large': 26}
        return mapping.get(self.tree_type, 21)

    def get_growth_factor(self):
        """
        Returns the growth factor based on age.
        """
        age = self.age_in_years()
        if age <= 2:
            return 0.6
        elif age <= 7:
            return 1.0
        else:
            return 1.4

    def get_dynamic_co2(self):
        """
        Returns the dynamic CO2 offset for this tree (rounded, never 0 unless no data).
        """
        try:
            base = self.get_base_co2()
            growth = self.get_growth_factor()
            sr = self.survival_rate if self.survival_rate is not None else 1.0
            co2 = base * growth * sr
            if co2 <= 0:
                return 21.0
            return round(co2, 2)
        except Exception:
            return 21.0
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Environmental impact fields
    survival_rate = models.FloatField(
        default=0.9,
        validators=[MinValueValidator(0.0)],
        help_text="Expected survival rate (0-1) for this tree"
    )
    is_alive = models.BooleanField(
        default=True,
        help_text="Is the tree currently alive?"
    )

    # Status
    STATUS_CHOICES = [
        ('alive', 'Alive & Healthy'),
        ('unhealthy', 'Unhealthy'),
        ('dead', 'Dead'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='alive',
        help_text="Current status of the tree"
    )

    def age_in_years(self):
        """
        Returns the age of the tree in years (float, rounded to 2 decimals).
        """
        from datetime import date
        if not self.planted_date:
            return 0.0
        today = date.today()
        delta = today - self.planted_date
        return round(delta.days / 365.25, 2)

    def growth_factor(self):
        """
        Returns a growth factor based on tree type and age.
        This can be tuned for more accuracy per species.
        """
        # Example: Different tree types absorb CO2 at different rates
        # Values are illustrative; adjust as needed for real data
        base_factors = {
            'neem': 22,      # kg/year
            'banyan': 30,
            'oak': 25,
            'mango': 18,
            'peepal': 28,
            'other': 21,
        }
        base = base_factors.get(self.tree_type, 21)
        # Assume young trees absorb less, mature trees more (simple model)
        age = self.age_in_years()
        if age < 1:
            return base * 0.5
        elif age < 3:
            return base * 0.8
        elif age < 10:
            return base
        else:
            return base * 1.1

    def calculate_co2(self):
        """
        Calculate estimated CO2 offset for this tree (kg/year),
        factoring in survival rate and if the tree is alive.
        """
        if not self.is_alive or self.status == 'dead':
            return 0.0
        co2 = self.growth_factor() * self.survival_rate
        return round(co2, 2)
    
    class Meta:
        verbose_name = 'Tree'
        verbose_name_plural = 'Trees'
        ordering = ['-planted_date']
    
    def __str__(self):
        return f"{self.name} - {self.donor_name} at {self.location}"
    
    def save(self, *args, **kwargs):
        """
        Override save method to automatically generate QR code.
        Called whenever a Tree is created or updated.
        """
        # Save the tree first (so it has an ID for the QR code URL)
        super().save(*args, **kwargs)
        
        # Automatically generate QR code after saving
        try:
            self.generate_qr_code()
        except Exception as e:
            # Silently fail - QR code is optional
            print(f"INFO: QR code auto-generation skipped - {str(e)}")
    
    def generate_qr_code(self):
        """
        Generate a QR code for this tree.
        Returns the relative path to the QR code image.
        Returns None if qrcode library is not installed.
        
        REQUIRED LIBRARIES:
        - qrcode[pil] - Install with: pip install qrcode[pil]
        - Pillow - Usually installed as dependency of qrcode[pil]
        """
        # Check if qrcode library is available
        if not QRCODE_AVAILABLE:
            print("WARNING: QR code generation failed.")
            print("SOLUTION: qrcode library is not installed.")
            print("Please run this command in your terminal:")
            print("  pip install qrcode[pil]")
            print("\nNote: If you are using a virtual environment, activate it first:")
            print("  For Windows: venv\\Scripts\\activate")
            print("  For Mac/Linux: source venv/bin/activate")
            return None
        
        try:
            from django.conf import settings
            
            # Build the full URL for the tree detail page
            # For local development, use a simple format
            qr_url = f"http://127.0.0.1:8000/trees/tree/{self.id}/"
            
            # Create QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_url)
            qr.make(fit=True)
            
            # Create image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Create media directory if it doesn't exist
            qr_dir = os.path.join(settings.MEDIA_ROOT, 'qrcodes')
            os.makedirs(qr_dir, exist_ok=True)
            
            # Save image
            qr_filename = f"tree_{self.id}_qr.png"
            qr_path = os.path.join(qr_dir, qr_filename)
            img.save(qr_path)
            
            # Return relative path for use in templates
            return f"qrcodes/{qr_filename}"
        
        except Exception as e:
            # Other errors (file system, Pillow issues, etc.)
            print(f"ERROR: QR code generation failed - {str(e)}")
            print("This might be due to a missing or incompatible Pillow library.")
            print("Please ensure both libraries are installed correctly:")
            print("  pip install qrcode[pil] --upgrade")
            return None
