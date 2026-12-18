from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from .models import EmailVerificationCode

User = get_user_model()


def check_password_strength(password, user=None):
    """Run Django's configured validators and raise a DRF ValidationError."""
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))
    return password


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)
    code = serializers.CharField(write_only=True, max_length=6)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'code')

    def validate_username(self, value):
        value = (value or '').strip()
        if len(value) < 2:
            raise serializers.ValidationError('用户名至少 2 个字符')
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('用户名已存在')
        return value

    def validate_email(self, value):
        value = (value or '').strip().lower()
        if not value:
            raise serializers.ValidationError('请输入邮箱')
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('该邮箱已被注册')
        return value

    def validate(self, data):
        check_password_strength(data['password'])
        return data

    def create(self, validated_data):
        code = validated_data.pop('code')
        email = validated_data['email']
        ok, message = EmailVerificationCode.consume(email, code)
        if not ok:
            raise serializers.ValidationError({'code': message})
        with transaction.atomic():
            user = User.objects.create_user(
                username=validated_data['username'],
                email=email,
                password=validated_data['password'],
            )
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField()

    def validate(self, data):
        password = data['password']
        username = (data.get('username') or '').strip()
        email = (data.get('email') or '').strip()

        if not username and not email:
            raise serializers.ValidationError('请输入用户名或邮箱')

        if email:
            user_obj = User.objects.filter(email__iexact=email).first()
            if not user_obj:
                raise serializers.ValidationError('用户名或密码错误')
            username = user_obj.username

        user = authenticate(username=username, password=password)
        if not user:
            raise serializers.ValidationError('用户名或密码错误')
        if user.status == 'banned':
            raise serializers.ValidationError('账号已被封禁')
        if user.status == 'deleted':
            raise serializers.ValidationError('账号已注销')
        return {'user': user}


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'avatar', 'status', 'can_submit',
                  'can_comment', 'is_staff', 'date_joined', 'last_login')


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('username', 'email', 'avatar', 'phone')

    def validate_avatar(self, value):
        if value and not value.lower().startswith(('http://', 'https://')):
            raise serializers.ValidationError('头像必须是 http(s) 地址')
        return value

    def validate_email(self, value):
        value = (value or '').strip().lower()
        if not value:
            return value
        qs = User.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('该邮箱已被注册')
        return value
