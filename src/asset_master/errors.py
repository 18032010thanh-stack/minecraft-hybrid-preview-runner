class AssetError(ValueError):
    """Invalid, missing or unsupported asset; never silently replace it."""


class MissingAsset(AssetError):
    pass


class UnsupportedAsset(AssetError):
    pass


class RightsError(AssetError):
    pass
