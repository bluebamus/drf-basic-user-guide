from django.contrib import admin
from .models import Profile, SocialAccount, Post

# Profile 모델을 관리자 페이지에 등록
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'date_of_birth', 'gender', 'created_at', 'updated_at')
    search_fields = ('user__username', 'bio')
    list_filter = ('gender', 'created_at', 'updated_at')
    # inlines = [SocialAccountInline, PostInline] # 나중에 인라인으로 추가할 수 있음

# SocialAccount 모델을 관리자 페이지에 등록
@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = ('profile', 'platform', 'username', 'url', 'created_at')
    search_fields = ('profile__user__username', 'username', 'platform')
    list_filter = ('platform', 'created_at')
    raw_id_fields = ('profile',)

# Post 모델을 관리자 페이지에 등록
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('profile', 'title', 'created_at', 'updated_at')
    search_fields = ('profile__user__username', 'title', 'content')
    list_filter = ('created_at', 'updated_at')
    raw_id_fields = ('profile',)
