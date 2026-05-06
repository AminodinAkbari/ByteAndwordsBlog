from django.contrib import admin
from Comment.models import CommentModel,CommentLike

# Register your models here.
admin.site.register(CommentModel)
admin.site.register(CommentLike)
