class BlogPostNotFoundError(Exception):
    pass


class BlogPostAlreadyPublishedError(Exception):
    pass


class BlogPostNotPublishedError(Exception):
    pass


class BlogCategoryNotFoundError(Exception):
    pass


class BlogCategoryAlreadyExistsError(Exception):
    pass


class BlogCategoryHasChildrenError(Exception):
    pass


class BlogCategoryCycleError(Exception):
    pass


class NotPostAuthorError(Exception):
    pass
