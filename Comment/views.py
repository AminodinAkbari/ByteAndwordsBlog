from rest_framework.generics import ListCreateAPIView,GenericAPIView
from rest_framework.mixins import UpdateModelMixin, DestroyModelMixin, RetrieveModelMixin
from rest_framework import status
from rest_framework.response import Response
from Utils.user_map_updater import userCommentMapUpdaterManager
UserCommentManager = userCommentMapUpdaterManager()
from Blog.custome_permissions import AuthorOrReadOnly, MaxCommentCountPerPost
from Comment.models import CommentModel
from Comment.serializer import CommentSerializer, UpdateCommentSerializer


class CommentsListCreateAPI(ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [MaxCommentCountPerPost, AuthorOrReadOnly]
    
    def create(self, request, **kwargs):
        """
        Custom create function :
            In this function we pass extra args (author id and post slug) into the serializer.
        """
        # TODO: if user reach maximum comments for a post , show status.HTTP_423_LOCKED for it.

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
    RetrieveModelMixin
):
    serializer_class = UpdateCommentSerializer
    lookup_field = 'pk'
    queryset = CommentModel.objects.all()
    permission_classes = [AuthorOrReadOnly,]

    def get(self, request, *args, **kwargs):
        return self.retrieve(self, request, *args, **kwargs)
    
    def patch(self, request, *args, **kwargs):
        # TODO: Current update method not set updated comment date time or any thing about when this updated.
        # TODO: With current logic , user can update his/her comments many and many times without limit !
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data)
    
    def delete(self, request, *args, **kwargs):
        UserCommentManager.user_delete_the_comment(kwargs['pk'])
        return self.destroy(self, request, *args, **kwargs)
    
