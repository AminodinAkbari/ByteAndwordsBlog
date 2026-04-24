from rest_framework.generics import ListCreateAPIView,GenericAPIView
from rest_framework.mixins import UpdateModelMixin, DestroyModelMixin, RetrieveModelMixin
from rest_framework import status
from rest_framework.response import Response

from Blog.custome_permissions import AuthorOrReadOnly, MaxCommentCountPerPost, TimeBasedEditPermission
from Comment.models import CommentModel
from Comment.serializer import CommentSerializer, UpdateCommentSerializer


class CommentsListCreateAPI(ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [MaxCommentCountPerPost, AuthorOrReadOnly]
    # permission_classes = [AuthorOrReadOnly, MaxCommentCountPerPost]
    
    def create(self, request, **kwargs):
        """
        Custom create function :
            In this function we pass extra args (author id and post slug) into the serializer.
        """
        # TODO: Instead of letting the serializer validation fail later, fetch the post early and return a 404 if it doesn’t exist.

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.validated_data['author'] = request.user.id
        serializer.validated_data['post'] = kwargs['post_slug']
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    def get_queryset(self):
        slug_arg = self.kwargs["post_slug"]
        qs = CommentModel.objects.filter(post__slug = slug_arg, is_approved = True)
        return qs
    
class UpdateDestroyCommentAPI(
    GenericAPIView,
    UpdateModelMixin,
    DestroyModelMixin,
    RetrieveModelMixin,
):
    serializer_class = UpdateCommentSerializer
    lookup_field = 'pk'
    queryset = CommentModel.objects.all()
    permission_classes = [AuthorOrReadOnly, TimeBasedEditPermission]
    
    def get(self, request, *args, **kwargs):
        return self.retrieve(request, args, kwargs)
    
    def patch(self, request, *args, **kwargs):
        return self.partial_update(request, *args, **kwargs)
    
    def delete(self, request, *args, **kwargs):
        return self.destroy(self, request, *args, **kwargs)
    
