import datetime

from drf_extra_fields.fields import Base64ImageField
from drf_writable_nested.serializers import WritableNestedModelSerializer
from rest_flex_fields import FlexFieldsModelSerializer
from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Profile, SocialAccount, Post, Author, Book, BorrowRecord

User = get_user_model()

# 사용자 정의 유효성 검사 클래스 예시: 특정 바이오 키워드 금지
class ForbiddenBioKeywordValidator:
    def __init__(self, forbidden_keyword="금지어"):
        self.forbidden_keyword = forbidden_keyword

    def __call__(self, value):
        if self.forbidden_keyword in value:
            raise serializers.ValidationError(
                f"바이오에 '{self.forbidden_keyword}'는 포함될 수 없습니다."
            )

class ForbiddenTitleKeywordValidator:
    def __init__(self, forbidden_keyword="비속어"):
        self.forbidden_keyword = forbidden_keyword

    def __call__(self, value):
        if self.forbidden_keyword in value:
            raise serializers.ValidationError(
                f"제목에 '{self.forbidden_keyword}'를 포함할 수 없습니다."
            )

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'password')
        read_only_fields = ('id',)

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        user = User.objects.create(**validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

class SocialAccountSerializer(serializers.ModelSerializer):
    profile = serializers.PrimaryKeyRelatedField(queryset=Profile.objects.all(), read_only=True)

    class Meta:
        model = SocialAccount
        fields = ('id', 'profile', 'platform', 'username', 'url')
        extra_kwargs = {
            'url': {'required': False, 'allow_blank': True},
        }
        validators = [
            serializers.UniqueTogetherValidator(
                queryset=SocialAccount.objects.all(),
                fields=['profile', 'platform', 'username'],
                message="동일한 프로필에 동일한 플랫폼과 사용자명을 가진 소셜 계정이 이미 존재합니다."
            )
        ]

    def create(self, validated_data):
        profile = self.context['request'].parser_context['kwargs'].get('profile') or self.context.get('profile')
        if not profile and 'profile' in self.context:
            profile = self.context['profile']

        social_account = SocialAccount.objects.create(profile=profile, **validated_data)
        return social_account

    def update(self, instance, validated_data):
        profile = self.context['request'].parser_context['kwargs'].get('profile') or self.context.get('profile')
        if not profile and 'profile' in self.context:
            profile = self.context['profile']

        if profile:
            instance.profile = profile

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

class PostSerializer(serializers.ModelSerializer):
    profile = serializers.PrimaryKeyRelatedField(queryset=Profile.objects.all(), read_only=True)
    image = Base64ImageField(required=False, allow_null=True)
    title = serializers.CharField(max_length=200, validators=[ForbiddenTitleKeywordValidator(forbidden_keyword="비속어")])

    class Meta:
        model = Post
        fields = ('id', 'profile', 'title', 'content', 'image', 'created_at')

    def create(self, validated_data):
        profile = self.context['request'].parser_context['kwargs'].get('profile') or self.context.get('profile')
        if not profile and 'profile' in self.context:
            profile = self.context['profile']

        post = Post.objects.create(profile=profile, **validated_data)
        return post

    def update(self, instance, validated_data):
        profile = self.context['request'].parser_context['kwargs'].get('profile') or self.context.get('profile')
        if not profile and 'profile' in self.context:
            profile = self.context['profile']

        if profile:
            instance.profile = profile

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


# Profile 모델을 위한 메인 시리얼라이저
# WritableNestedModelSerializer를 상속받아 중첩된 객체(SocialAccount, Post)의 생성/업데이트를 지원합니다.
# FlexFieldsModelSerializer를 상속받아 동적 필드 선택(expand, fields)을 지원합니다.
# HyperlinkedModelSerializer를 상속받아 하이퍼링크된 관계를 표현합니다.
class ProfileSerializer(
    WritableNestedModelSerializer,
    FlexFieldsModelSerializer,
    serializers.HyperlinkedModelSerializer,
):
    """
    Profile 모델의 데이터를 직렬화/역직렬화합니다.
    SocialAccount와 Post를 중첩하여 처리하며, Base64 이미지 필드와 동적 필드 선택을 지원합니다.
    User 모델과의 중첩된 생성/업데이트를 지원하고, 하이퍼링크된 필드를 포함합니다.
    """

    # HyperlinkedIdentityField: 해당 객체의 상세 URL을 반환하는 읽기 전용 필드입니다.
    # view_name: URL 패턴의 이름을 지정합니다. (예: 'profile-detail')
    # lookup_field: URL에서 객체를 조회할 필드를 지정합니다. (기본값: 'pk')
    url = serializers.HyperlinkedIdentityField(
        view_name="profile-detail", lookup_field="pk", help_text="프로필 상세 정보 URL"
    )

    # Base64ImageField: 프로필 사진을 Base64 문자열로 처리합니다.
    profile_picture = Base64ImageField(
        required=False, allow_null=True, help_text="Base64 인코딩된 프로필 사진"
    )

    # 중첩 시리얼라이저: Profile 생성/업데이트 시 User 객체도 함께 생성/업데이트됩니다.
    # UserSerializer를 사용하여 User 모델의 필드를 중첩하여 처리합니다.
    # required=True: Profile 생성 시 User 정보는 필수입니다.
    # allow_null=False: User 정보는 null이 될 수 없습니다.
    user = UserSerializer(required=True, help_text="연결된 사용자 정보")

    # 중첩 시리얼라이저: Profile 생성/업데이트 시 SocialAccount 객체들도 함께 생성/업데이트됩니다.
    # many=True: 여러 개의 SocialAccount 객체를 처리합니다.
    # required=False: SocialAccount가 필수가 아님을 나타냅니다.
    social_accounts = SocialAccountSerializer(
        many=True, required=False, help_text="사용자의 소셜 미디어 계정 목록"
    )

    # 중첩 시리얼라이저: Profile 생성/업데이트 시 Post 객체들도 함께 생성/업데이트됩니다.
    posts = PostSerializer(many=True, required=False, help_text="사용자의 게시물 목록")

    # SerializerMethodField: 모델에 존재하지 않는 필드를 시리얼라이저에서 계산하여 반환합니다.
    # get_full_name 메서드를 통해 사용자 이름을 반환합니다.
    full_name = serializers.SerializerMethodField(
        help_text="사용자의 전체 이름 (User 모델에서 가져옴)"
    )

    # 사용자 모델의 username 필드를 직접 포함합니다.
    # source='user.username': Profile 모델의 user 필드를 통해 User 모델의 username에 접근합니다.
    # read_only=True: UserSerializer에서 username을 직접 수정할 수 있으므로, 여기서는 읽기 전용으로 설정합니다.
    username = serializers.CharField(
        source="user.username", read_only=True, help_text="사용자명"
    )

    class Meta:
        model = Profile
        fields = (
            "url",
            "id",
            "user",
            "username",
            "bio",
            "profile_picture",
            "date_of_birth",
            "gender",
            "social_accounts",
            "posts",
            "full_name",
            "created_at",
            "updated_at",
        )
        # read_only_fields: 읽기 전용 필드를 지정합니다.
        read_only_fields = ("id", "created_at", "updated_at", "full_name", "username")
        # extra_kwargs: 필드에 대한 추가 옵션을 설정합니다.
        extra_kwargs = {
            "bio": {
                "help_text": "사용자 자기소개",
                "validators": [ForbiddenBioKeywordValidator(forbidden_keyword="바보")],
            },
            "date_of_birth": {"help_text": "사용자의 생년월일"},
            "gender": {"help_text": "사용자의 성별"},
        }
        # expand_fields: drf-flex-fields에서 사용할 확장 가능한 필드를 정의합니다.
        # 이 필드들은 요청 시 'expand' 쿼리 파라미터를 통해 확장될 수 있습니다.
        expand_fields = {
            "user": UserSerializer,  # User 모델 전체 필드 확장
            "social_accounts": SocialAccountSerializer,  # SocialAccount 전체 필드 확장
            "posts": PostSerializer,  # Post 전체 필드 확장
        }

    # SerializerMethodField인 full_name의 값을 반환하는 메서드
    def get_full_name(self, obj):
        # obj는 현재 Profile 인스턴스입니다.
        return f"{obj.user.first_name} {obj.user.last_name}".strip()

    # 필드 레벨 유효성 검사 예시: 생년월일이 미래 날짜가 아닌지 확인
    def validate_date_of_birth(self, value):
        if value and value > datetime.date.today():
            raise serializers.ValidationError("생년월일은 미래 날짜일 수 없습니다.")
        return value

    # 객체 레벨 유효성 검사 예시: 성별이 유효한 선택지인지 확인 (모델에서 이미 처리되지만 시리얼라이저에서 재확인)
    def validate(self, data):
        gender = data.get("gender", self.instance.gender if self.instance else None)
        if gender and gender not in [choice[0] for choice in Profile.GENDER_CHOICES]:
            raise serializers.ValidationError({"gender": "유효하지 않은 성별입니다."})
        return data

    # Profile 객체 생성 시 호출됩니다.
    # drf-writable-nested가 중첩된 객체들을 자동으로 처리하도록 합니다.
    def create(self, validated_data):
        # User 데이터를 추출하고 UserSerializer를 사용하여 User 객체를 생성합니다.
        user_data = validated_data.pop("user")
        user_serializer = self.fields["user"]
        user = user_serializer.create(validated_data=user_data)

        # SocialAccount 데이터를 추출합니다.
        social_accounts_data = validated_data.pop("social_accounts", [])
        # Post 데이터를 추출합니다.
        posts_data = validated_data.pop("posts", [])

        # Profile 객체를 생성합니다.
        profile = Profile.objects.create(user=user, **validated_data)

        # SocialAccount 객체들을 생성하고 Profile에 연결합니다.
        for social_account_data in social_accounts_data:
            social_account_serializer = SocialAccountSerializer(data=social_account_data)
            social_account_serializer.is_valid(raise_exception=True)
            social_account_serializer.save(profile=profile)

        # Post 객체들을 생성하고 Profile에 연결합니다.
        for post_data in posts_data:
            post_serializer = PostSerializer(data=post_data)
            post_serializer.is_valid(raise_exception=True)
            post_serializer.save(profile=profile)

        return profile

    # Profile 객체 업데이트 시 호출됩니다.
    # drf-writable-nested가 중첩된 객체들을 자동으로 처리하도록 합니다.
    def update(self, instance, validated_data):
        # User 데이터를 추출하고 UserSerializer를 사용하여 User 객체를 업데이트합니다.
        user_data = validated_data.pop("user", {})
        user_serializer = self.fields["user"]
        user_serializer.update(instance.user, validated_data=user_data)

        # SocialAccount 데이터를 추출합니다.
        social_accounts_data = validated_data.pop("social_accounts", [])
        # Post 데이터를 추출합니다.
        posts_data = validated_data.pop("posts", [])

        # Profile 객체의 필드를 업데이트합니다.
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update SocialAccounts
        incoming_social_account_ids = {
            item.get("id") for item in social_accounts_data if item.get("id")
        }
        current_social_accounts = instance.social_accounts.all()

        # 삭제할 SocialAccount 객체들을 식별하고 삭제합니다.
        for social_account in current_social_accounts:
            if social_account.id not in incoming_social_account_ids:
                social_account.delete()

        # SocialAccount 객체들을 생성하거나 업데이트합니다.
        for social_account_data in social_accounts_data:
            social_account_id = social_account_data.get("id")
            if social_account_id:
                # 기존 SocialAccount 객체 업데이트
                social_account = SocialAccount.objects.get(
                    id=social_account_id, profile=instance
                )
                social_account_serializer = SocialAccountSerializer(
                    instance=social_account, data=social_account_data, partial=True
                )
                social_account_serializer.is_valid(raise_exception=True)
                social_account_serializer.save()
            else:
                # 새로운 SocialAccount 객체 생성
                social_account_serializer = SocialAccountSerializer(data=social_account_data)
                social_account_serializer.is_valid(raise_exception=True)
                social_account_serializer.save(profile=instance)

        # Update Posts
        incoming_post_ids = {item.get("id") for item in posts_data if item.get("id")}
        current_posts = instance.posts.all()

        for post in current_posts:
            if post.id not in incoming_post_ids:
                post.delete()

        for post_data in posts_data:
            post_id = post_data.get("id")
            if post_id:
                # 기존 Post 객체 업데이트
                post = Post.objects.get(id=post_id, profile=instance)
                post_serializer = PostSerializer(instance=post, data=post_data, partial=True)
                post_serializer.is_valid(raise_exception=True)
                post_serializer.save()
            else:
                # 새로운 Post 객체 생성
                post_serializer = PostSerializer(data=post_data)
                post_serializer.is_valid(raise_exception=True)
                post_serializer.save(profile=instance)

        return instance

# New serializers for Author, Book, and BorrowRecord
class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = '__all__'

class BookDetailSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True) # Nested serializer for author
    class Meta:
        model = Book
        fields = '__all__'

class BorrowRecordSerializer(serializers.ModelSerializer):
    book_id = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all(), source='book', write_only=True)
    book = BookDetailSerializer(read_only=True)

    class Meta:
        model = BorrowRecord
        fields = ('id', 'user', 'book_id', 'book', 'borrow_date', 'return_date')
        read_only_fields = ('user', 'borrow_date')

    def validate(self, data):
        book = data.get('book')
        if book and book.quantity <= 0:
            raise serializers.ValidationError({"book_id": "이 책은 현재 재고가 없습니다."})
        return data

    def create(self, validated_data):
        user = validated_data.pop('user', self.context['request'].user)
        book = validated_data.pop('book')

        book.quantity -= 1
        book.save()
        borrow_record = BorrowRecord.objects.create(user=user, book=book, **validated_data)
        return borrow_record