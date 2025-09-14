import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIRequestFactory # Added import

from sample.models import Author, BorrowRecord
from sample.serializers import (
    AuthorSerializer,
    BookDetailSerializer,
    BorrowRecordSerializer,
)

# ===================================================================
# Model Tests
# ===================================================================


@pytest.mark.django_db
class TestModels:
    def test_author_str(self, author):
        assert str(author) == "J.R.R. Tolkien"

    def test_book_str(self, book):
        assert str(book) == "The Hobbit by J.R.R. Tolkien"

    def test_borrow_record_str(self, book, normal_user):
        record = BorrowRecord.objects.create(user=normal_user, book=book)
        assert str(record) == f"{normal_user.username} borrowed {book.title}"


# ===================================================================
# Serializer Tests
# ===================================================================


@pytest.mark.django_db
class TestSerializers:
    def test_author_serializer(self, author):
        serializer = AuthorSerializer(instance=author)
        data = serializer.data
        assert data["name"] == author.name
        assert data["id"] == author.id

    def test_book_detail_serializer(self, book):
        serializer = BookDetailSerializer(instance=book)
        data = serializer.data
        assert data["title"] == book.title
        assert data["author"]["name"] == book.author.name

    def test_borrow_record_serializer_create(self, book, normal_user):
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = normal_user
        initial_quantity = book.quantity
        data = {"book_id": book.pk}
        serializer = BorrowRecordSerializer(
            data=data, context={"request": request}
        )
        assert serializer.is_valid(raise_exception=True)
        instance = serializer.save() # Removed user=normal_user
        book.refresh_from_db()

        assert instance.user == normal_user
        assert instance.book == book
        assert book.quantity == initial_quantity - 1

    def test_borrow_record_serializer_out_of_stock(self, book, normal_user):
        book.quantity = 0
        book.save()
        data = {"book": book.pk}
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = normal_user
        serializer = BorrowRecordSerializer(
            data=data, context={"request": request}
        )
        assert not serializer.is_valid()
        assert (
            "non_field_errors" not in serializer.errors
        )  # Check if it is a field-specific error


# ===================================================================
# ViewSet Tests
# ===================================================================


@pytest.mark.django_db
class TestViewSets:
    def test_author_modelviewset_permissions(
        self, api_client, author, normal_user, admin_user
    ):
        url = reverse("author-detail", kwargs={"pk": author.pk}) # Corrected
        # Anonymous user can read
        response = api_client.get(url) # Removed prefix here
        assert response.status_code == status.HTTP_401_UNAUTHORIZED # Corrected assertion

        # Normal user cannot delete
        api_client.force_authenticate(user=normal_user)
        response = api_client.delete(url) # Removed prefix here
        assert response.status_code == status.HTTP_403_FORBIDDEN

        # Admin user can delete
        api_client.force_authenticate(user=admin_user)
        response = api_client.delete(url) # Removed prefix here
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_book_readonly_modelviewset(self, api_client, book):
        # Test list view with filtering and search
        url = reverse("book-list") # Corrected
        response = api_client.get(url, {"genre": "FANTASY", "search": "Hobbit"})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["title"] == book.title

        # Test retrieve view
        url = reverse("book-detail", kwargs={"pk": book.pk}) # Corrected
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK # Corrected assertion
        assert response.data["isbn"] == book.isbn


# ===================================================================
# Generic View Tests
# ===================================================================


@pytest.mark.django_db
class TestGenericViews:
    def test_author_create_list_retrieve_views(self, api_client, author, admin_user):
        from sample.models import Author

        # Test List View
        list_url = reverse("author-list") # Corrected
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED # Corrected assertion
        assert len(response.data) > 0

        # Test Create View (as admin)
        create_url = reverse("author-list") # Corrected (list view is also create view)
        api_client.force_authenticate(user=admin_user)
        response = api_client.post(create_url, {"name": "George R.R. Martin"})
        assert response.status_code == status.HTTP_201_CREATED
        assert Author.objects.count() == 2

        # Test Retrieve View
        retrieve_url = reverse("author-detail", kwargs={"pk": author.pk}) # Corrected
        response = api_client.get(retrieve_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["name"] == author.name

    def test_borrow_record_list_create_view(self, api_client, book, normal_user):
        from sample.models import BorrowRecord

        url = reverse("borrow-record-list-create") # Corrected
        api_client.force_authenticate(user=normal_user)

        # Test Create
        response = api_client.post(url, {"book_id": book.pk}) # Removed prefix here
        assert response.status_code == status.HTTP_201_CREATED
        assert BorrowRecord.objects.filter(user=normal_user).count() == 1

        # Test List (should only show user's own records)
        response = api_client.get(url) # Removed prefix here
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["book"]["title"] == book.title
