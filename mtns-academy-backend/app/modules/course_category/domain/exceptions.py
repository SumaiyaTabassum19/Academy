class CourseCategoryNotFoundError(Exception):
    pass


class CourseCategoryAlreadyExistsError(Exception):
    pass


class CourseCategoryCycleError(Exception):
    pass


class CourseCategoryHasChildrenError(Exception):
    pass
