from rest_flex_fields.views import FlexFieldsMixin
from rest_framework import viewsets, generics # Added generics
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAdminUser # Added IsAdminUser

from .models import Post, Profile, SocialAccount, Author, Book, BorrowRecord # Added Author, Book, BorrowRecord
from .serializers import PostSerializer, ProfileSerializer, SocialAccountSerializer, AuthorSerializer, BookDetailSerializer, BorrowRecordSerializer # Added new serializers


# Profile 모델에 대한 ViewSet
class ProfileViewSet(FlexFieldsMixin, viewsets.ModelViewSet):
    """
    Profile 객체를 생성, 조회, 업데이트, 삭제하는 API 뷰셋.
    drf-flex-fields의 FlexFieldsMixin을 사용하여 동적 필드 선택을 지원합니다.
    """

    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [
        IsAuthenticatedOrReadOnly
    ]  # 인증된 사용자만 쓰기 가능, 나머지는 읽기만 가능
    permit_list_fields = [
        "id",
        "user",
        "bio",
        "profile_picture",
        "date_of_birth",
        "gender",
    ]  # 목록 조회 시 허용할 필드
    # expand_fields = ['user', 'social_accounts', 'posts'] # 기본적으로 확장할 필드 (선택 사항)

    # 특정 사용자 프로필만 조회하도록 필터링 (선택 사항)
    def get_queryset(self):
        queryset = super().get_queryset()
        # 예시: 현재 로그인한 사용자의 프로필만 보거나, 특정 쿼리 파라미터로 필터링
        # if self.request.user.is_authenticated:
        #     return queryset.filter(user=self.request.user)
        return queryset


# SocialAccount 모델에 대한 ViewSet
class SocialAccountViewSet(viewsets.ModelViewSet):
    """
    SocialAccount 객체를 생성, 조회, 업데이트, 삭제하는 API 뷰셋.
    """

    queryset = SocialAccount.objects.all()
    serializer_class = SocialAccountSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    # 특정 프로필에 속한 소셜 계정만 조회하도록 필터링
    def get_queryset(self):
        queryset = super().get_queryset()
        profile_pk = self.kwargs.get(
            "profile_pk"
        )  # drf-nested-routers를 통해 전달된 profile_pk
        if profile_pk:
            return queryset.filter(profile=profile_pk)
        return queryset


# Post 모델에 대한 ViewSet
class PostViewSet(viewsets.ModelViewSet):
    """
    Post 객체를 생성, 조회, 업데이트, 삭제하는 API 뷰셋.
    """

    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    # 특정 프로필에 속한 게시물만 조회하도록 필터링
    def get_queryset(self):
        queryset = super().get_queryset()
        profile_pk = self.kwargs.get(
            "profile_pk"
        )  # drf-nested-routers를 통해 전달된 profile_pk
        if profile_pk:
            return queryset.filter(profile=profile_pk)
        return queryset


# Author ViewSet
class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAdminUser] # Only admin can manage authors

# Book ReadOnly ViewSet
class BookViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookDetailSerializer # Using BookDetailSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

# BorrowRecord ListCreateAPIView and RetrieveUpdateDestroyAPIView
class BorrowRecordListCreateView(generics.ListCreateAPIView):
    queryset = BorrowRecord.objects.all()
    serializer_class = BorrowRecordSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        # Set the user to the current authenticated user
        serializer.save(user=self.request.user)

class BorrowRecordDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = BorrowRecord.objects.all()
    serializer_class = BorrowRecordSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]