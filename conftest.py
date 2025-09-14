pytest_plugins = ["pytest_django"]
import pytest
from django.contrib.auth import get_user_model

@pytest.fixture
def api_client():
    """Fixture for a DRF API client."""
    from rest_framework.test import APIClient
    return APIClient()

@pytest.fixture
def normal_user(db):
    """Fixture for a regular user."""
    User = get_user_model()
    return User.objects.create_user(username='user', password='password123', email='user@example.com')

@pytest.fixture
def admin_user(db):
    """Fixture for an admin user."""
    User = get_user_model()
    return User.objects.create_superuser(username='admin', password='password123', email='admin@example.com')

@pytest.fixture
def author(db):
    """Fixture for an author."""
    from sample.models import Author
    return Author.objects.create(name='J.R.R. Tolkien', birth_date='1892-01-03')

@pytest.fixture
def book(db, author):
    """Fixture for a book."""
    from sample.models import Book
    return Book.objects.create(
        title='The Hobbit',
        author=author,
        isbn='9780345339683',
        publication_date='1937-09-21',
        genre='FANTASY',
        quantity=5
    )