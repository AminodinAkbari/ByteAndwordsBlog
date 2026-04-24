from rest_framework.exceptions import APIException

class Locked(APIException):
    status_code = 423
    default_detail = 'You have reached the maximum number of comments for this post.'

class EditTimeLimitExceeded(APIException):
    status_code = 423
    default_detail = 'Editing time for this comment has expired.'
    default_code = 'edit_time_expired'