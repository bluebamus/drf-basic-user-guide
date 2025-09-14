import pytest
from datetime import date
from io import BytesIO
from PIL import Image
import base64

# ===================================================================
# 헬퍼 함수
# ===================================================================

def create_image_base64(filename="test_image.png"):
    """테스트용 Base64 인코딩된 이미지 문자열을 생성합니다."""
    image = Image.new('RGB', (100, 100), color = 'red')
    byte_arr = BytesIO()
    image.save(byte_arr, format='PNG')
    return f"data:image/png;base64,{base64.b64encode(byte_arr.getvalue()).decode('utf-8')}"

# ===================================================================
# UserSerializer 테스트
# ===================================================================

@pytest.mark.django_db
def test_user_serializer_create():
    """UserSerializer의 생성 기능을 테스트합니다.
    비밀번호가 안전하게 해싱되는지 확인합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.serializers import UserSerializer
    User = get_user_model()
    data = {
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'securepassword123',
        'first_name': 'Test',
        'last_name': 'User'
    }
    serializer = UserSerializer(data=data)
    assert serializer.is_valid(raise_exception=True)
    user = serializer.save()

    assert user.username == 'testuser'
    assert user.email == 'test@example.com'
    assert user.first_name == 'Test'
    assert user.last_name == 'User'
    assert user.check_password('securepassword123') # 비밀번호 해싱 확인

@pytest.mark.django_db
def test_user_serializer_update():
    """UserSerializer의 업데이트 기능을 테스트합니다.
    비밀번호 변경 및 다른 필드 업데이트를 확인합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.serializers import UserSerializer
    User = get_user_model()
    user = User.objects.create_user(username='olduser', email='old@example.com', password='oldpassword')
    data = {
        'username': 'newuser',
        'email': 'new@example.com',
        'password': 'newpassword123',
        'first_name': 'Updated',
        'last_name': 'Name'
    }
    serializer = UserSerializer(instance=user, data=data, partial=True)
    assert serializer.is_valid(raise_exception=True)
    updated_user = serializer.save()

    assert updated_user.username == 'newuser'
    assert updated_user.email == 'new@example.com'
    assert updated_user.first_name == 'Updated'
    assert updated_user.last_name == 'Name'
    assert updated_user.check_password('newpassword123') # 새 비밀번호 해싱 확인

@pytest.mark.django_db
def test_user_serializer_validation_missing_fields():
    """UserSerializer의 필수 필드 유효성 검사를 테스트합니다.
    사용자명과 이메일이 없을 때 에러를 발생시키는지 확인합니다.
    """
    from sample.serializers import UserSerializer
    # 생성 시나리오: username 누락
    data_no_username = {'email': 'test@example.com', 'password': 'password'}
    serializer = UserSerializer(data=data_no_username)
    assert not serializer.is_valid()
    assert 'username' in serializer.errors
    assert "이 필드는 필수 항목입니다." in serializer.errors['username'][0]

    # 생성 시나리오: email 누락
    data_no_email = {'username': 'testuser', 'password': 'password'}
    serializer = UserSerializer(data=data_no_email)
    assert not serializer.is_valid()
    assert 'email' in serializer.errors
    assert "이 필드는 필수 항목입니다." in serializer.errors['email'][0]

# ===================================================================
# SocialAccountSerializer 테스트
# ===================================================================

@pytest.mark.django_db
def test_social_account_serializer_create():
    """SocialAccountSerializer의 생성 기능을 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.models import Profile
    from sample.serializers import SocialAccountSerializer
    User = get_user_model()
    user = User.objects.create_user(username='testuser_sa', email='sa@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Test Bio')
    data = {
        'profile': profile.id,
        'platform': 'FB',
        'username': 'facebook_user',
        'url': 'https://facebook.com/facebook_user'
    }
    serializer = SocialAccountSerializer(data=data)
    assert serializer.is_valid(raise_exception=True)
    social_account = serializer.save()

    assert social_account.profile == profile
    assert social_account.platform == 'FB'
    assert social_account.username == 'facebook_user'
    assert social_account.url == 'https://facebook.com/facebook_user'

@pytest.mark.django_db
def test_social_account_serializer_validation_url_required_for_other():
    """SocialAccountSerializer의 '기타' 플랫폼 URL 필수 유효성 검사를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.models import Profile, SocialAccount
    from sample.serializers import SocialAccountSerializer
    User = get_user_model()
    user = User.objects.create_user(username='testuser_sa_val', email='sa_val@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Test Bio')

    # 'OT' 플랫폼인데 URL이 없는 경우 (생성)
    data = {
        'profile': profile.id,
        'platform': 'OT',
        'username': 'other_user',
        'url': ''
    }
    serializer = SocialAccountSerializer(data=data)
    assert not serializer.is_valid()
    assert 'url' in serializer.errors
    assert "기타 플랫폼의 경우 URL은 필수입니다." in serializer.errors['url'][0]

    # 'OT' 플랫폼인데 URL이 있는 경우 (생성)
    data['url'] = 'https://other.com/other_user'
    serializer = SocialAccountSerializer(data=data)
    assert serializer.is_valid(raise_exception=True)

    # 'OT' 플랫폼으로 업데이트 시 URL이 없는 경우
    social_account = SocialAccount.objects.create(profile=profile, platform='FB', username='fb_user', url='https://fb.com/fb_user')
    update_data = {
        'platform': 'OT',
        'url': ''
    }
    serializer = SocialAccountSerializer(instance=social_account, data=update_data, partial=True)
    assert not serializer.is_valid()
    assert 'url' in serializer.errors
    assert "기타 플랫폼의 경우 URL은 필수입니다." in serializer.errors['url'][0]

@pytest.mark.django_db
def test_social_account_serializer_validation_twitter_username_length():
    """SocialAccountSerializer의 트위터 사용자명 길이 제한 유효성 검사를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.models import Profile, SocialAccount
    from sample.serializers import SocialAccountSerializer
    User = get_user_model()
    user = User.objects.create_user(username='testuser_tw', email='tw@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Test Bio')

    # 트위터 사용자명 15자 초과 (생성)
    data = {
        'profile': profile.id,
        'platform': 'TW',
        'username': 'thisusernameistoolongforatwitteraccount', # 38자
        'url': 'https://twitter.com/longusername'
    }
    serializer = SocialAccountSerializer(data=data)
    assert not serializer.is_valid()
    assert 'username' in serializer.errors
    assert "트위터 사용자명은 15자를 초과할 수 없습니다." in serializer.errors['username'][0]

    # 트위터 사용자명 15자 이내 (생성)
    data['username'] = 'short_tw_id' # 12자
    serializer = SocialAccountSerializer(data=data)
    assert serializer.is_valid(raise_exception=True)

    # 트위터 사용자명 15자 초과 (업데이트)
    social_account = SocialAccount.objects.create(profile=profile, platform='FB', username='fb_user', url='https://fb.com/fb_user')
    update_data = {
        'platform': 'TW',
        'username': 'thisusernameistoolongforatwitteraccount'
    }
    serializer = SocialAccountSerializer(instance=social_account, data=update_data, partial=True)
    assert not serializer.is_valid()
    assert 'username' in serializer.errors
    assert "트위터 사용자명은 15자를 초과할 수 없습니다." in serializer.errors['username'][0]

@pytest.mark.django_db
def test_social_account_serializer_validation_unique_together():
    """SocialAccountSerializer의 UniqueTogetherValidator를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.models import Profile, SocialAccount
    from sample.serializers import SocialAccountSerializer
    User = get_user_model()
    user = User.objects.create_user(username='testuser_unique', email='unique@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Test Bio')
    SocialAccount.objects.create(profile=profile, platform='FB', username='unique_fb_user')

    # 동일한 profile, platform, username으로 생성 시도
    data = {
        'profile': profile.id,
        'platform': 'FB',
        'username': 'unique_fb_user'
    }
    serializer = SocialAccountSerializer(data=data)
    assert not serializer.is_valid()
    assert 'non_field_errors' in serializer.errors
    assert "동일한 프로필에 동일한 플랫폼과 사용자명을 가진 소셜 계정이 이미 존재합니다." in serializer.errors['non_field_errors'][0]
# ===================================================================
# PostSerializer 테스트
# ===================================================================

@pytest.mark.django_db
def test_post_serializer_create():
    """PostSerializer의 생성 기능을 테스트합니다.
    Base64 이미지 필드 처리를 확인합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.models import Profile, Post
    from sample.serializers import PostSerializer
    User = get_user_model()
    user = User.objects.create_user(username='testuser_post', email='post@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Post Bio')
    base64_image = create_image_base64()

    data = {
        'profile': profile.id,
        'title': 'My First Post',
        'content': 'This is the content of my first post.',
        'image': base64_image
    }
    serializer = PostSerializer(data=data)
    assert serializer.is_valid(raise_exception=True)
    post = serializer.save()

    assert post.profile == profile
    assert post.title == 'My First Post'
    assert post.content == 'This is the content of my first post.'
    assert post.image.name.startswith('post_images/')
    assert post.image.name.endswith('.png')

@pytest.mark.django_db
def test_post_serializer_validation_title_forbidden_word():
    """PostSerializer의 제목 금지어 유효성 검사를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from sample.models import Profile
    from sample.serializers import PostSerializer
    User = get_user_model()
    user = User.objects.create_user(username='testuser_post_val', email='post_val@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Post Bio')

    # 제목에 금지어 포함
    data = {
        'profile': profile.id,
        'title': '이것은 비속어 게시물입니다.',
        'content': '내용'
    }
    serializer = PostSerializer(data=data)
    assert not serializer.is_valid()
    assert 'title' in serializer.errors
    assert "제목에 '비속어'를 포함할 수 없습니다." in serializer.errors['title'][0]
    # 제목에 금지어 없음
    data['title'] = '정상적인 게시물'
    serializer = PostSerializer(data=data)
    assert serializer.is_valid(raise_exception=True)

# ===================================================================
# ProfileSerializer 테스트
# ===================================================================

@pytest.mark.django_db
def test_profile_serializer_create_nested():
    """ProfileSerializer의 중첩된 생성 기능을 테스트합니다.
    User, SocialAccount, Post가 함께 생성되는지 확인합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from rest_framework.reverse import reverse
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    base64_profile_image = create_image_base64("profile.png")
    base64_post_image = create_image_base64("post.png")

    data = {
        'user': {
            'username': 'nested_user',
            'email': 'nested@example.com',
            'password': 'nestedpassword',
            'first_name': 'Nested',
            'last_name': 'User'
        },
        'bio': 'This is a nested profile bio.',
        'profile_picture': base64_profile_image,
        'date_of_birth': '2000-01-01',
        'gender': 'M',
        'social_accounts': [
            {'platform': 'FB', 'username': 'nested_fb', 'url': 'https://fb.com/nested_fb'},
            {'platform': 'TW', 'username': 'nested_tw', 'url': 'https://tw.com/nested_tw'}
        ],
        'posts': [
            {'title': 'Nested Post 1', 'content': 'Content 1', 'image': base64_post_image},
            {'title': 'Nested Post 2', 'content': 'Content 2'}
        ]
    }
    serializer = ProfileSerializer(data=data, context={'request': request})
    assert serializer.is_valid(raise_exception=True)
    profile = serializer.save()

    assert profile.user.username == 'nested_user'
    assert profile.user.email == 'nested@example.com'
    assert profile.user.check_password('nestedpassword')
    assert profile.bio == 'This is a nested profile bio.'
    assert profile.profile_picture.name.startswith('profile_pictures/')
    assert profile.date_of_birth == date(2000, 1, 1)
    assert profile.gender == 'M'
    assert profile.social_accounts.count() == 2
    assert profile.posts.count() == 2
    assert serializer.data['url'] == reverse('profile-detail', kwargs={'pk': profile.pk}, request=request)

    # SocialAccount 확인
    fb_account = profile.social_accounts.get(platform='FB')
    assert fb_account.username == 'nested_fb'
    assert fb_account.url == 'https://fb.com/nested_fb'

    # Post 확인
    post1 = profile.posts.get(title='Nested Post 1')
    assert post1.content == 'Content 1'
    assert post1.image.name.startswith('post_images/')

@pytest.mark.django_db
def test_profile_serializer_update_nested():
    """ProfileSerializer의 중첩된 업데이트 기능을 테스트합니다.
    User, Profile 필드, SocialAccount, Post의 업데이트 및 삭제를 확인합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile, SocialAccount, Post
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    # Initial data creation
    user = User.objects.create_user(username='update_user', email='update@example.com', password='oldpassword')
    profile = Profile.objects.create(user=user, bio='Original Bio', date_of_birth='1990-01-01', gender='F')
    social_account1 = SocialAccount.objects.create(profile=profile, platform='FB', username='fb_old', url='https://fb.com/fb_old')
    social_account2 = SocialAccount.objects.create(profile=profile, platform='TW', username='tw_old', url='https://tw.com/tw_old')
    post1 = Post.objects.create(profile=profile, title='Old Post 1', content='Old Content 1')
    post2 = Post.objects.create(profile=profile, title='Old Post 2', content='Old Content 2')

    # Update data
    update_data = {
        'user': {
            'email': 'updated@example.com',
            'password': 'newpassword',
            'first_name': 'Updated'
        },
        'bio': 'Updated Bio',
        'date_of_birth': '1995-05-05',
        'social_accounts': [
            {'id': social_account1.id, 'platform': 'FB', 'username': 'fb_updated', 'url': 'https://fb.com/fb_updated'}, # Update
            {'platform': 'IG', 'username': 'ig_new', 'url': 'https://ig.com/ig_new'} # Add new
        ],
        'posts': [
            {'id': post1.id, 'title': 'Updated Post 1', 'content': 'Updated Content 1'}, # Update
            {'title': 'New Post 3', 'content': 'New Content 3'} # Add new
        ]
        # social_account2 and post2 will be excluded from data and thus deleted
    }

    serializer = ProfileSerializer(instance=profile, data=update_data, partial=True, context={'request': request})
    assert serializer.is_valid(raise_exception=True)
    updated_profile = serializer.save()

    # Verify User update
    updated_user = updated_profile.user
    assert updated_user.email == 'updated@example.com'
    assert updated_user.first_name == 'Updated'
    assert updated_user.check_password('newpassword')

    # Verify Profile field update
    assert updated_profile.bio == 'Updated Bio'
    assert updated_profile.date_of_birth == date(1995, 5, 5)

    # Verify SocialAccount update and deletion
    assert updated_profile.social_accounts.count() == 2
    assert not SocialAccount.objects.filter(id=social_account2.id).exists() # Verify social_account2 deletion

    fb_updated = updated_profile.social_accounts.get(platform='FB')
    assert fb_updated.username == 'fb_updated'
    assert fb_updated.url == 'https://fb.com/fb_updated'

    ig_new = updated_profile.social_accounts.get(platform='IG')
    assert ig_new.username == 'ig_new'

    # Verify Post update and deletion
    assert updated_profile.posts.count() == 2
    assert not Post.objects.filter(id=post2.id).exists() # Verify post2 deletion

    post1_updated = updated_profile.posts.get(title='Updated Post 1')
    assert post1_updated.content == 'Updated Content 1'

    post3_new = updated_profile.posts.get(title='New Post 3')
    assert post3_new.content == 'New Content 3'

@pytest.mark.django_db
def test_profile_serializer_validation_forbidden_bio_keyword():
    """ProfileSerializer의 사용자 정의 바이오 금지어 유효성 검사를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='bio_user', email='bio@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Good Bio')

    # 바이오에 금지어 포함 (생성)
    data_create = {
        'user': {
            'username': 'bio_user_forbidden',
            'email': 'bio_forbidden@example.com',
            'password': 'password'
        },
        'bio': '이것은 바보 같은 바이오입니다.',
        'date_of_birth': '2000-01-01',
        'gender': 'M'
    }
    serializer_create = ProfileSerializer(data=data_create, context={'request': request})
    assert not serializer_create.is_valid()
    assert 'bio' in serializer_create.errors
    assert "바이오에 '바보'는 포함될 수 없습니다." in serializer_create.errors['bio'][0]

    # 바이오에 금지어 포함 (업데이트)
    update_data = {
        'bio': '업데이트된 바이오에 바보가 있습니다.'
    }
    serializer_update = ProfileSerializer(instance=profile, data=update_data, partial=True, context={'request': request})
    assert not serializer_update.is_valid()
    assert 'bio' in serializer_update.errors
    assert "바이오에 '바보'는 포함될 수 없습니다." in serializer_update.errors['bio'][0]

@pytest.mark.django_db
def test_profile_serializer_validation_date_of_birth_future():
    """ProfileSerializer의 생년월일 미래 날짜 유효성 검사를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='dob_user', email='dob@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='DOB Bio')

    # 생년월일이 미래 날짜 (생성)
    future_date = (date.today().replace(year=date.today().year + 1)).strftime('%Y-%m-%d')
    data_create = {
        'user': {
            'username': 'dob_user_future',
            'email': 'dob_future@example.com',
            'password': 'password'
        },
        'bio': 'Bio',
        'date_of_birth': future_date,
        'gender': 'M'
    }
    serializer_create = ProfileSerializer(data=data_create, context={'request': request})
    assert not serializer_create.is_valid()
    assert 'date_of_birth' in serializer_create.errors
    assert "생년월일은 미래 날짜일 수 없습니다." in serializer_create.errors['date_of_birth'][0]

    # 생년월일이 미래 날짜 (업데이트)
    update_data = {
        'date_of_birth': future_date
    }
    serializer_update = ProfileSerializer(instance=profile, data=update_data, partial=True, context={'request': request})
    assert not serializer_update.is_valid()
    assert 'date_of_birth' in serializer_update.errors
    assert "생년월일은 미래 날짜일 수 없습니다." in serializer_update.errors['date_of_birth'][0]

@pytest.mark.django_db
def test_profile_serializer_full_name_field():
    """ProfileSerializer의 full_name SerializerMethodField를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='full_name_user', email='fn@example.com', password='password', first_name='John', last_name='Doe')
    profile = Profile.objects.create(user=user, bio='Full Name Bio')

    serializer = ProfileSerializer(instance=profile, context={'request': request})
    assert serializer.data['full_name'] == 'John Doe'

    user_no_last_name = User.objects.create_user(username='full_name_user2', email='fn2@example.com', password='password', first_name='Jane')
    profile_no_last_name = Profile.objects.create(user=user_no_last_name, bio='Full Name Bio 2')
    serializer_no_last_name = ProfileSerializer(instance=profile_no_last_name, context={'request': request})
    assert serializer_no_last_name.data['full_name'] == 'Jane'

@pytest.mark.django_db
def test_profile_serializer_username_field():
    """ProfileSerializer의 username CharField(source='user.username')를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='profile_username_test', email='put@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Profile Username Bio')

    serializer = ProfileSerializer(instance=profile, context={'request': request})
    assert serializer.data['username'] == 'profile_username_test'

@pytest.mark.django_db
def test_profile_serializer_hyperlinked_url():
    """ProfileSerializer의 HyperlinkedIdentityField를 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from rest_framework.reverse import reverse
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='hyperlink_user', email='hl@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Hyperlink Bio')

    serializer = ProfileSerializer(instance=profile, context={'request': request})
    expected_url = reverse('profile-detail', kwargs={'pk': profile.pk}, request=request)
    assert serializer.data['url'] == expected_url

@pytest.mark.django_db
def test_profile_serializer_flex_fields_expand():
    """ProfileSerializer의 drf-flex-fields expand 기능을 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile, SocialAccount, Post
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='flex_user', email='flex@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Flex Bio')
    SocialAccount.objects.create(profile=profile, platform='FB', username='flex_fb')
    Post.objects.create(profile=profile, title='Flex Post', content='Flex Content')

    # user와 social_accounts 확장
    request_expanded = Request(factory.get('/?expand=user,social_accounts'))
    serializer = ProfileSerializer(instance=profile, context={'request': request_expanded})
    data = serializer.data

    assert 'user' in data
    assert 'username' in data['user']
    assert 'email' in data['user']
    assert 'social_accounts' in data
    assert len(data['social_accounts']) == 1
    assert data['social_accounts'][0]['username'] == 'flex_fb'
    assert 'posts' in data # posts는 항상 포함됨
    # posts만 확장
    request_expanded_posts = factory.get('/?expand=posts')
    serializer_posts = ProfileSerializer(instance=profile, context={'request': request_expanded_posts})
    data_posts = serializer_posts.data

    assert 'posts' in data_posts
    assert len(data_posts['posts']) == 1
    assert data_posts['posts'][0]['title'] == 'Flex Post'
    assert 'user' not in data_posts # user는 확장되지 않음

@pytest.mark.django_db
def test_profile_serializer_flex_fields_fields():
    """ProfileSerializer의 drf-flex-fields fields 기능을 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='flex_fields_user', email='flex_fields@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Flex Fields Bio')

    # bio와 username 필드만 요청
    request_fields = Request(factory.get('/?fields=bio,username'))
    serializer = ProfileSerializer(instance=profile, context={'request': request_fields})
    data = serializer.data

    assert 'bio' in data
    assert 'username' in data
    assert 'id' not in data # id는 기본적으로 포함되지만 fields로 제한하면 제외됨
    assert 'date_of_birth' not in data
    assert data['bio'] == 'Flex Fields Bio'
    assert data['username'] == 'flex_fields_user'

@pytest.mark.django_db
def test_profile_serializer_flex_fields_expand_and_fields_together():
    """ProfileSerializer의 drf-flex-fields expand와 fields 조합 기능을 테스트합니다.
    """
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIRequestFactory
    from sample.models import Profile, SocialAccount
    from sample.serializers import ProfileSerializer
    from rest_framework.request import Request # Corrected indentation
    User = get_user_model()
    factory = APIRequestFactory()
    request = Request(factory.get('/')) # Wrap WSGIRequest in DRF Request
    user = User.objects.create_user(username='flex_combo_user', email='flex_combo@example.com', password='password')
    profile = Profile.objects.create(user=user, bio='Flex Combo Bio')
    SocialAccount.objects.create(profile=profile, platform='FB', username='flex_combo_fb')

    # user를 확장하고, bio와 social_accounts 필드만 요청
    request_combo = Request(factory.get('/?expand=user&fields=bio,social_accounts,user'))
    serializer = ProfileSerializer(instance=profile, context={'request': request_combo})
    data = serializer.data

    assert 'bio' in data
    assert 'social_accounts' in data
    assert 'user' in data
    assert 'username' not in data # fields에 명시되지 않았으므로 제외
    assert 'email' in data['user']
    assert data['social_accounts'][0]['username'] == 'flex_combo_fb'