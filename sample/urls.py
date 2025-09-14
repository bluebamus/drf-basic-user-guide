from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_nested.routers import NestedDefaultRouter

from . import views

# ===================================================================
# DRF Nested Routers 설정
# ===================================================================

# 1. 기본 라우터: ProfileViewSet을 등록합니다.
#    URL 예시: /profiles/
router = DefaultRouter()
router.register(r"profiles", views.ProfileViewSet, basename="profile")
router.register(r"authors", views.AuthorViewSet, basename="author") # Added
router.register(r"books", views.BookViewSet, basename="book") # Added

# 2. 중첩 라우터: Profile 아래에 SocialAccount와 Post를 중첩하여 등록합니다.
#    URL 예시:
#    /profiles/{profile_pk}/social-accounts/
#    /profiles/{profile_pk}/posts/
profiles_router = NestedDefaultRouter(router, r"profiles", lookup="profile")
profiles_router.register(
    r"social-accounts", views.SocialAccountViewSet, basename="profile-social-account"
)
profiles_router.register(r"posts", views.PostViewSet, basename="profile-post")

# ===================================================================
# URL Patterns
# ===================================================================

urlpatterns = [
    # 기본 라우터의 URL을 포함합니다.
    path("", include(router.urls)),
    # 중첩 라우터의 URL을 포함합니다.
    path("", include(profiles_router.urls)),
    # BorrowRecord URLs (using generic views)
    path("borrow-records/", views.BorrowRecordListCreateView.as_view(), name="borrow-record-list-create"), # Added
    path("borrow-records/<int:pk>/", views.BorrowRecordDetailView.as_view(), name="borrow-record-detail"), # Added
]