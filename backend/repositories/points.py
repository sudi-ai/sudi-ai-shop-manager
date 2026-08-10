"""Point balance and transaction access with atomic reservations."""

import uuid

class PointsRepository:
    def __init__(self, database): self.database=database
    def balance(self,user_id): return self.database.scalar("SELECT points FROM users WHERE id=?",(user_id,))
    def list_for_user(self,user_id): return self.database.query("SELECT * FROM point_transactions WHERE user_id=? ORDER BY rowid DESC",(user_id,))

    def reserve(self,user_id,amount,description,created_time):
        amount=max(0,int(amount))
        if not amount:return {"reserved":0,"balance":int(self.balance(user_id) or 0)}
        if self.database.execute("UPDATE users SET points=points-? WHERE id=? AND points>=?",(amount,user_id,amount))!=1:
            raise ValueError(f"积分不足：本次预计需要 {amount} 积分")
        try:
            self.database.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)",(uuid.uuid4().hex,user_id,-amount,"reserve",description,created_time))
        except Exception:
            self.database.execute("UPDATE users SET points=points+? WHERE id=?",(amount,user_id))
            raise
        return {"reserved":amount,"balance":int(self.balance(user_id) or 0)}

    def refund(self,user_id,amount,description,created_time):
        amount=max(0,int(amount))
        if amount:
            self.database.execute("UPDATE users SET points=points+? WHERE id=?",(amount,user_id))
            self.database.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)",(uuid.uuid4().hex,user_id,amount,"refund",description,created_time))
        return {"refunded":amount,"balance":int(self.balance(user_id) or 0)}
