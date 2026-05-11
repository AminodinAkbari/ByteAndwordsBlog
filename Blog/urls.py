"""
URL configuration for Blog project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from rest_framework.routers import DefaultRouter
from django.conf.urls.static import static
from django.urls import path, include
from Posts.views import (
    PublishedPostViewSet,
    CRUDPostsViewset,
    PostsImagesView,
    CRUDTagView,
    PostsListView,
    CategoryViewSet
    )

from Comment.views import CommentsListCreateAPI, UpdateDestroyCommentAPI, toggle_like
from Authorization.views import CurrentUserAPI
from User.views import PublicUserDetail, meViewSet, RegisterView
from Utils.Health.test_db_connection import health_check

from rest_framework_simplejwt.views import TokenRefreshView
from Authorization.views import CustomTokenObtainPairView

# TODO: Why just 'posts' urls listed in API root address ? (API root address means : 127.0.0.1:8001 or 8000)

router = DefaultRouter(trailing_slash=False) 
router.register(r'posts-lists' , PublishedPostViewSet, basename = 'posts')
router.register(r'post' , CRUDPostsViewset, basename = 'post (CRUD)')
router.register(r'posts' , PostsListView , basename = 'posts-search')

router.register(r'categories/', CategoryViewSet, basename='categories'),

urlpatterns = [
    path('admin/', admin.site.urls),
    path('post_images/', PostsImagesView.as_view({"get": "list", "post": "create"})),
    path('post_images/<int:pk>/', PostsImagesView.as_view({
        "get": "retrieve",
        "delete": "destroy",
        "put": "update",
        "patch": "partial_update"
    })),

    path('comments/<str:post_slug>' , CommentsListCreateAPI.as_view()),
    path('comments-update-delete/<int:pk>' , UpdateDestroyCommentAPI.as_view()),
    path('comments/<int:comment_id>/like/', toggle_like, name='toggle-like'),

    path('tags/', CRUDTagView.as_view({"get" : "list"})),
    path('tags/<str:slug>', CRUDTagView.as_view({
        "post" : "create",
        "get": "retrieve",
        "delete": "destroy",
        "patch": "partial_update"
    })),

    # Button for login/logout pages for the DRF browsable API only.
    path('api-auth/', include('rest_framework.urls')),
] + static(settings.MEDIA_URL , document_root = settings.MEDIA_ROOT)



# Include tokens
urlpatterns += [
    path('token/' , CustomTokenObtainPairView.as_view() , name="token_obtain"),
    path('token/refresh' , TokenRefreshView.as_view() , name="token_refresh")
]

# Including all user urls
me_avatar = meViewSet.as_view({"patch" : "avatar"})
me_view_urls = [
    path('me/', CurrentUserAPI.as_view(), name='current_user'),
    path('me/avatar/' , me_avatar , name = "current_user_change_avatar"),
    path('register/', RegisterView.as_view(), name='register'),
    path('users/<str:username>/', PublicUserDetail.as_view(), name='public-user-detail'),
]

# Healt endpoints
health_endpoints = [
    path('db_health' , health_check , name = "database_health_check")
]

urlpatterns += me_view_urls
urlpatterns += router.urls
urlpatterns += health_endpoints
