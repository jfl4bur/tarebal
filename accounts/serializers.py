"""
Serializers para la aplicación de cuentas.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserProfile, Team, TeamMembership, UserInvitation

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo User.
    """
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'is_active', 'date_joined'
        ]
        read_only_fields = ['id', 'date_joined']
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer para el modelo UserProfile (alineado con el modelo real)."""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'phone', 'location', 'website', 'company', 'position',
            'skills', 'preferences'
        ]
        read_only_fields = ['id']


class TeamMembershipSerializer(serializers.ModelSerializer):
    """Serializer para TeamMembership (alineado con el modelo real)."""
    user = UserSerializer(read_only=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    
    class Meta:
        model = TeamMembership
        fields = [
            'id', 'user', 'team', 'role', 'role_display', 'joined_at'
        ]
        read_only_fields = ['id', 'joined_at']


class TeamSerializer(serializers.ModelSerializer):
    """Serializer para Team (alineado con el modelo real)."""
    members_count = serializers.SerializerMethodField()
    owner = UserSerializer(read_only=True)
    
    class Meta:
        model = Team
        fields = [
            'id', 'name', 'description', 'owner', 'is_active',
            'members_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_members_count(self, obj):
        return obj.members.count()


class TeamDetailSerializer(TeamSerializer):
    """
    Serializer detallado para Team con miembros.
    """
    members = TeamMembershipSerializer(source='teammembership_set', many=True, read_only=True)
    
    class Meta(TeamSerializer.Meta):
        fields = TeamSerializer.Meta.fields + ['members']


class UserInvitationSerializer(serializers.ModelSerializer):
    """Serializer para UserInvitation (alineado con el modelo real)."""
    invited_by = UserSerializer(read_only=True)
    team = TeamSerializer(read_only=True)
    
    class Meta:
        model = UserInvitation
        fields = [
            'id', 'email', 'team', 'invited_by', 'role', 'is_accepted',
            'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at']


class CreateUserInvitationSerializer(serializers.ModelSerializer):
    """
    Serializer para crear invitaciones.
    """
    class Meta:
        model = UserInvitation
        fields = ['email', 'team', 'role']


class AcceptInvitationSerializer(serializers.Serializer):
    """
    Serializer para aceptar invitaciones.
    """
    invitation_id = serializers.UUIDField()
    accept = serializers.BooleanField()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer para registro de usuarios.
    """
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name', 'password',
            'password_confirm'
        ]
    
    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError("Las contraseñas no coinciden.")
        return data
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer para cambiar contraseña.
    """
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)
    new_password_confirm = serializers.CharField(required=True)
    
    def validate(self, data):
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError("Las contraseñas no coinciden.")
        return data


class UpdateProfileSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar perfil de usuario.
    """
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name'
        ] 