# Django Template Project

A reusable Django project template with document management, user authentication, and admin functionality. This template supports three user journeys: admin, logged-in user, and anonymous user.

## Features

- **Custom User Model**: Extensible user model for future customization
- **Document Management**: Upload, view, edit, and delete documents with flexible metadata
- **User Authentication**: Registration, login, and logout functionality
- **Permission System**: Public/private document visibility with proper access controls
- **Admin Interface**: Full Django admin integration for managing users and documents
- **Management Commands**: Structure for creating custom admin scripts
- **Three User Journeys**:
  - **Admin**: Full access to Django admin, can manage all objects, run management commands
  - **Logged-in User**: Can upload documents, manage own documents, view public documents
  - **Anonymous User**: Can view landing page and browse public documents

## Project Structure

```
DjangoTemplate26/
├── config/             # Project settings package
│   ├── settings/       # Split settings (base, development, production)
│   ├── urls.py         # Root URL configuration
│   └── wsgi.py         # WSGI=API mapping between a web server and a Python web-app
├── core/               # Core/shared functionality (landing page)
├── documents/          # Document management app
│   └── management/     # Management commands
│       └── commands/
├── media/             # User uploaded files
├── static/            # Static files (CSS, JS)
├── templates/          # Django templates (HTML)
└── users/              # User authentication app
```

## Setup Instructions

### Prerequisites

- Python 3.12 or higher (for Django 6)
- pip (Python package manager)

### Quick Installation & Running
1. **Setup the project**:
   ```bash
   ./setup.sh
   # chmod +x ./setup.sh # may need to run this to enable you to execute the script
   ```
2. **Run the web server locally for testing** (recommended):
   ```bash
   ./run.sh
   # chmod +x ./run.sh # may need to run this to enable you to execute the script
   ```


### Installation - Full

1. **Clone or copy this template** to your new project directory

2. **Create a virtual environment** (recommended):
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   source venv/bin/activate.fish # On Fish 
   ```

3. **Install dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Set up environment variables** (optional):
   - Copy `.env.example` to `.env` (if you have one)
   - Set `SECRET_KEY` and other environment variables as needed
   - For development, defaults are used if environment variables are not set

5. **Run migrations**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create a superuser** (for admin access):
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server**:
   ```bash
   python manage.py runserver
   # or 
   ./run.sh
   ```

8. **Access the application**:
   - Landing page: http://127.0.0.1:8000/
   - Admin interface: http://127.0.0.1:8000/admin/
   - Documents: http://127.0.0.1:8000/documents/

## Usage

### Admin User

1. Log in to the Django admin interface at `/admin/`
2. Manage all users and documents
3. Run management commands via `python manage.py <command>`
4. Example command: `python manage.py example_command`

### Regular User

1. Register a new account at `/accounts/register/`
2. Log in at `/accounts/login/`
3. Upload documents at `/documents/upload/`
4. Manage your documents at `/my/documents/`
5. View public documents at `/documents/`

### Anonymous User

1. View the landing page at `/`
2. Browse public documents at `/documents/`
3. View document details (public documents only)
4. Register or log in to upload documents

## Document Model

The Document model includes flexible metadata fields that can be customized for different use cases:

- **Basic fields**: title, description, file, owner
- **Metadata fields**: subject, lecture_date, tags
- **Visibility**: is_public (boolean)
- **Timestamps**: upload_datetime, updated_at

### Example Use Cases

- **University Notes**: Use `subject` for course name, `lecture_date` for lecture date
- **Media Files**: Use `subject` for media type, add custom fields as needed
- **General Documents**: Use tags for categorization

## Customization

### Adding Custom Fields to User Model

Edit `users/models.py` to add fields to the User model:
```python
class User(AbstractUser):
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    # Add more fields as needed
```

### Adding Custom Fields to Document Model

Edit `documents/models.py` to add fields to the Document model:
```python
class Document(models.Model):
    # ... existing fields ...
    custom_field = models.CharField(max_length=100, blank=True)
    # Add more fields as needed
```

### Creating Management Commands

Create new commands in `documents/management/commands/`:
```python
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Your command description'
    
    def handle(self, *args, **options):
        # Your command logic here
        pass
```

Run with: `python manage.py your_command_name`

## Settings

The project uses split settings:
- `config/settings/base.py`: Base settings shared across all environments
- `config/settings/development.py`: Development-specific settings
- `config/settings/production.py`: Production-specific settings

Switch between environments by changing `DJANGO_SETTINGS_MODULE` in `manage.py` or via environment variable.

## URL Structure

- `/` - Landing page

- `/accounts/login/` - Login
- `/accounts/logout/` - Logout
- `/accounts/register/` - Registration

- `/documents/` - Public documents list
- `/documents/my/` - User's own documents
- `/documents/<id>/` - Document detail
- `/documents/upload/` - Upload document
- `/documents/<id>/edit/` - Edit document
- `/documents/<id>/delete/` - Delete document

- `/admin/` - Django admin interface

## Security Notes

- Change `SECRET_KEY` in production (use environment variable)
- Set `DEBUG=False` in production
- Configure `ALLOWED_HOSTS` for production
- Use HTTPS in production
- Review and adjust security settings in `config/settings/production.py`


## Support

For Django-specific questions, refer to the [Django Documentation](https://docs.djangoproject.com/).
