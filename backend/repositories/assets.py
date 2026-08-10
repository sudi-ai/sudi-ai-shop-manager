"""Product asset data access."""

class AssetsRepository:
    def __init__(self, database): self.database=database
    def list_for_product(self, product_id, user_id): return self.database.query("SELECT a.* FROM product_assets a JOIN products p ON p.id=a.product_id WHERE a.product_id=? AND p.user_id=? ORDER BY a.rowid",(product_id,user_id))
    def get(self, asset_id, user_id):
        rows=self.database.query("SELECT a.* FROM product_assets a JOIN products p ON p.id=a.product_id WHERE a.id=? AND p.user_id=?",(asset_id,user_id)); return rows[0] if rows else None
