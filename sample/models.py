from django.db import models
from django.conf import settings

class Author(models.Model):
    name = models.CharField(max_length=100)
    birth_date = models.DateField(null=True, blank=True)
    biography = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class Book(models.Model):
    GENRE_CHOICES = [
        ('FANTASY', 'Fantasy'),
        ('SCIFI', 'Science Fiction'),
        ('MYSTERY', 'Mystery'),
        ('THRILLER', 'Thriller'),
        ('ROMANCE', 'Romance'),
        ('HORROR', 'Horror'),
        ('HISTORY', 'History'),
        ('BIOGRAPHY', 'Biography'),
        ('POETRY', 'Poetry'),
        ('OTHER', 'Other'),
    ]
    title = models.CharField(max_length=200)
    author = models.ForeignKey(Author, on_delete=models.CASCADE)
    isbn = models.CharField(max_length=13, unique=True)
    publication_date = models.DateField()
    genre = models.CharField(max_length=10, choices=GENRE_CHOICES)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.title} by {self.author.name}"

class BorrowRecord(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    borrow_date = models.DateField(auto_now_add=True)
    return_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} borrowed {self.book.title}"

class Profile(models.Model):
    """
    사용자 프로필을 나타내는 모델.
    Django의 기본 User 모델과 1:1 관계를 가집니다.
    """
    GENDER_CHOICES = [
        ('M', '남성'),
        ('F', '여성'),
        ('O', '기타'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile', verbose_name="사용자")
    bio = models.TextField(blank=True, verbose_name="소개")
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True, verbose_name="프로필 사진")
    date_of_birth = models.DateField(blank=True, null=True, verbose_name="생년월일")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, verbose_name="성별")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="생성일")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="수정일")

    class Meta:
        verbose_name = "프로필"
        verbose_name_plural = "프로필"
        ordering = ['-created_at'] # 최신 프로필이 먼저 오도록 정렬

    def __str__(self):
        return f"{self.user.username}의 프로필"

class SocialAccount(models.Model):
    """
    프로필에 연결된 소셜 미디어 계정을 나타내는 모델.
    """
    PLATFORM_CHOICES = [
        ('FB', 'Facebook'),
        ('TW', 'Twitter'),
        ('IG', 'Instagram'),
        ('LN', 'LinkedIn'),
        ('GH', 'GitHub'),
        ('OT', '기타'),
    ]

    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='social_accounts', verbose_name="프로필")
    platform = models.CharField(max_length=2, choices=PLATFORM_CHOICES, verbose_name="플랫폼")
    username = models.CharField(max_length=100, verbose_name="사용자명")
    url = models.URLField(blank=True, verbose_name="프로필 URL")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="생성일")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="수정일")

    class Meta:
        verbose_name = "소셜 계정"
        verbose_name_plural = "소셜 계정"
        unique_together = ('profile', 'platform', 'username') # 프로필당 동일 플랫폼/사용자명 중복 방지
        ordering = ['platform', 'username'] # 플랫폼 및 사용자명으로 정렬

    def __str__(self):
        return f"{self.profile.user.username}의 {self.get_platform_display()} 계정 ({self.username})"

class Post(models.Model):
    """
    프로필이 작성한 게시물을 나타내는 모델.
    """
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='posts', verbose_name="프로필")
    title = models.CharField(max_length=200, verbose_name="제목")
    content = models.TextField(verbose_name="내용")
    image = models.ImageField(upload_to='post_images/', blank=True, null=True, verbose_name="게시물 이미지")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="생성일")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="수정일")

    class Meta:
        verbose_name = "게시물"
        verbose_name_plural = "게시물"
        ordering = ['-created_at'] # 최신 게시물이 먼저 오도록 정렬

    def __str__(self):
        return f"{self.profile.user.username}의 게시물: {self.title[:30]}..."