from celery import shared_task

from django.conf import settings
from openrouter import OpenRouter
from Posts.models import Post

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=30,
    retry_kwargs={'max_retries': 3}
)
def generate_post_summary_task(self, post_slug: str) -> None:
    """
    Generate summary using AI for new post.
    All logs in this task will apear in celery logs instead log files.
    """
    post = Post.objects.get(slug=post_slug)

    settings.logger.info(f"Requesting to AI - Post : {post_slug}")

    with OpenRouter(api_key=settings.OPENROUTER_API_KEY) as client:
        response = client.chat.send(
        model="gpt-4o-mini",
        messages=[
             {
                "role": "system", "content": "You are a helpful assistant \
                that generates a summary of an article."
             },
             {
                "role": "user", "content": f"Generate a summary  \
                of the following article: {post.content}"
             }
        ]
    )

    settings.logger.info("Done. AI response received")

    summary = response.choices[0].message.content

    post.summary = summary
    post.save(update_fields=['summary'])

    settings.logger.info(f"SUMMARY SAVED IN DATABASE FOR post slug :{post_slug}")
