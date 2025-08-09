"""
Vistas para la aplicación de cuentas.
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from datetime import timedelta

from .models import UserProfile, Team, TeamMembership, UserInvitation
from .serializers import (
    UserSerializer, UserProfileSerializer, TeamSerializer, TeamDetailSerializer,
    TeamMembershipSerializer, UserInvitationSerializer, CreateUserInvitationSerializer,
    AcceptInvitationSerializer, UserRegistrationSerializer, ChangePasswordSerializer,
    UpdateProfileSerializer
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de usuarios.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filtrar usuarios según permisos.
        """
        if self.request.user.is_staff:
            return User.objects.all()
        return User.objects.filter(id=self.request.user.id)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Obtener información del usuario actual.
        """
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['put', 'patch'])
    def update_profile(self, request):
        """
        Actualizar perfil del usuario actual.
        """
        serializer = UpdateProfileSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """
        Cambiar contraseña del usuario actual.
        """
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            if not user.check_password(serializer.validated_data['old_password']):
                return Response(
                    {'error': 'Contraseña actual incorrecta'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            user.set_password(serializer.validated_data['new_password'])
            user.save()
            return Response({'message': 'Contraseña cambiada exitosamente'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserProfileViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de perfiles de usuario.
    """
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filtrar perfiles según permisos.
        """
        if self.request.user.is_staff:
            return UserProfile.objects.all()
        return UserProfile.objects.filter(user=self.request.user)


class TeamViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de equipos.
    """
    queryset = Team.objects.all()
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filtrar equipos según permisos del usuario.
        """
        user = self.request.user
        if user.is_staff:
            return Team.objects.all()
        
        # Equipos donde el usuario es miembro
        return Team.objects.filter(members=user)
    
    def get_serializer_class(self):
        """
        Usar serializer detallado para acciones de detalle.
        """
        if self.action in ['retrieve', 'update', 'partial_update']:
            return TeamDetailSerializer
        return TeamSerializer
    
    def perform_create(self, serializer):
        """
        Asignar el usuario actual como creador del equipo.
        """
        team = serializer.save(owner=self.request.user)
        
        # Crear membresía automática para el creador
        TeamMembership.objects.create(
            user=self.request.user,
            team=team,
            role='owner'
        )
    
    @action(detail=True, methods=['post'])
    def invite_member(self, request, pk=None):
        """
        Invitar un miembro al equipo.
        """
        team = self.get_object()
        
        # Verificar permisos
        membership = TeamMembership.objects.get(user=request.user, team=team)
        if membership.role not in ['owner', 'admin']:
            return Response(
                {'error': 'No tienes permisos para invitar miembros'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = CreateUserInvitationSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            role = serializer.validated_data['role']
            
            # Verificar que no existe ya una invitación pendiente
            if UserInvitation.objects.filter(email=email, team=team, is_accepted=False).exists():
                return Response(
                    {'error': 'Ya existe una invitación pendiente para este email'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Crear invitación
            invitation = UserInvitation.objects.create(
                email=email,
                team=team,
                role=role,
                invited_by=request.user,
                expires_at=timezone.now() + timedelta(days=7)
            )
            
            # TODO: Enviar email de invitación
            
            return Response(
                UserInvitationSerializer(invitation).data,
                status=status.HTTP_201_CREATED
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def leave_team(self, request, pk=None):
        """
        Abandonar un equipo.
        """
        team = self.get_object()
        
        try:
            membership = TeamMembership.objects.get(user=request.user, team=team)
            
            # No permitir que el propietario abandone el equipo
            if membership.role == 'owner':
                return Response(
                    {'error': 'El propietario no puede abandonar el equipo'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            membership.delete()
            return Response({'message': 'Has abandonado el equipo exitosamente'})
            
        except TeamMembership.DoesNotExist:
            return Response(
                {'error': 'No eres miembro de este equipo'}, 
                status=status.HTTP_400_BAD_REQUEST
            )


class UserInvitationViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de invitaciones.
    """
    queryset = UserInvitation.objects.all()
    serializer_class = UserInvitationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filtrar invitaciones según el usuario.
        """
        user = self.request.user
        return UserInvitation.objects.filter(email=user.email)
    
    @action(detail=False, methods=['post'])
    def accept_invitation(self, request):
        """
        Aceptar o rechazar una invitación.
        """
        serializer = AcceptInvitationSerializer(data=request.data)
        if serializer.is_valid():
            invitation_id = serializer.validated_data['invitation_id']
            accept = serializer.validated_data['accept']
            
            try:
                invitation = UserInvitation.objects.get(
                    id=invitation_id,
                    email=request.user.email,
                    is_accepted=False
                )
                
                if invitation.expires_at < timezone.now():
                    return Response(
                        {'error': 'La invitación ha expirado'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if accept:
                    with transaction.atomic():
                        # Crear membresía
                        TeamMembership.objects.create(
                            user=request.user,
                            team=invitation.team,
                            role=invitation.role,
                        )
                        
                        # Marcar invitación como aceptada
                        invitation.is_accepted = True
                        invitation.save()
                    
                    return Response({'message': 'Invitación aceptada exitosamente'})
                else:
                    invitation.is_accepted = False
                    invitation.save()
                    return Response({'message': 'Invitación rechazada'})
                    
            except UserInvitation.DoesNotExist:
                return Response(
                    {'error': 'Invitación no encontrada'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserRegistrationView(APIView):
    """
    Vista para registro de usuarios.
    """
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        """
        Registrar un nuevo usuario.
        """
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                user = serializer.save()
                # Crear perfil automáticamente
                UserProfile.objects.create(user=user)
                
            return Response(
                {
                    'message': 'Usuario registrado exitosamente',
                    'user': UserSerializer(user).data
                },
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CurrentUserView(APIView):
    """
    Vista para obtener información del usuario actual.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """
        Obtener información del usuario actual.
        """
        serializer = UserSerializer(request.user)
        return Response(serializer.data) 