from rest_framework.generics import RetrieveUpdateAPIView
from User.serializer import UsersListingSerializer
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
# TODO: We have Authorization and User model. check we correct about it ? we should remove one of those ?

class CurrentUserAPI(RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UsersListingSerializer

    def get_object(self):
        return self.request.user

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = TokenObtainPairSerializer
