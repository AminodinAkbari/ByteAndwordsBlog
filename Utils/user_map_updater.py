from Blog.settings import MAXIMUM_COMMENT_COUNT_FOR_A_POST

from Authorization.models import CustomAuthenticationUser
from Comment.models import CommentModel
from Posts.models import Post

class userCommentMapUpdaterManager:
    def __init__(self):
        self.maximum_comments_per_post = MAXIMUM_COMMENT_COUNT_FOR_A_POST
    
    @classmethod
    def update_map_on_each_comment(cls, comment_id):
        """
        Create a map for user object in database. if a user commented for a post, with this function \
            we set a dictionary like this for it :
            {post id : count of comments (start one 1)}
        """
        # Get comment and user models.
        comment_obj = CommentModel.objects.get(id = comment_id)
        user_obj = CustomAuthenticationUser.objects.get(id = comment_obj.author.id)
        
        if comment_obj is None or user_obj is None: 
            return {"ERROR" : "Can't verify comment / user object."}
        
        comment_map = user_obj.comments_map if user_obj.comments_map is not None else {}
        
        # Check if user already comment for this post
        comment_for_post = comment_map.get(str(comment_obj.post.id)) \
            if len(comment_map) != 0 \
            else None
            
        if comment_for_post is not None:
            # If the user already have a comment for post, increase the comments count by 1. 
            comment_map[str(comment_obj.post.id)] += 1
        
        else:
            # If newly commented for post, we set 1 for that post id in comments_map.
            comment_map[comment_obj.post.id] = 1
        
        user_obj.comments_map = comment_map
        user_obj.save(update_fields=['comments_map'])
        
    def can_user_comment_again(self, user_id, post_slug):
        """
        Check comments map for requested user, return Error if each maximum comments number for a post.
        """
        # Set user object to none. with this, if user not authenticated, we not check anything about it's object. 
        user_obj = CustomAuthenticationUser.objects.get(id = user_id) if user_id is not None else None
        comment_map = user_obj.comments_map if user_obj is not None else None
        requested_post = Post.objects.get(slug = post_slug)
        
        if user_obj and requested_post:
            
            comments_count = comment_map[str(requested_post.id)] if comment_map is not None \
                and str(requested_post.id) in comment_map \
                    else 0
            
            if comments_count >= self.maximum_comments_per_post:
                return False

            return True
        
    def user_delete_the_comment(self, comment_id):
        """
        Decrease 1 point in comments map for a post.
        """
        comment_obj = CommentModel.objects.get(id = comment_id)
        user_obj = comment_obj.author
        post_id = str(comment_obj.post.id)
        
        comment_map = user_obj.comments_map
        
        comment_map[post_id] -= 1
        user_obj.comments_map = comment_map
        user_obj.save(update_fields=['comments_map'])