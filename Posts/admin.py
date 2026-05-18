from django.contrib import admin
from Posts import models

admin.site.register(models.Post)
admin.site.register(models.Tag)
admin.site.register(models.Category)
admin.site.register(models.PostImages)
admin.site.register(models.PostView)
