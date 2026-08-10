"""User-scoped and administrator AI cost analytics."""
class AILogsRepository:
    def __init__(self,database):self.database=database
    def list(self,user_id,limit=100):return self.database.query("SELECT * FROM ai_call_logs WHERE user_id=? ORDER BY rowid DESC LIMIT ?",(user_id,int(limit)))
    def summary(self,user_id):return self.database.query("SELECT COUNT(*) calls,COALESCE(SUM(cost),0) cost,COALESCE(AVG(CASE WHEN success=0 THEN 1.0 ELSE 0 END),0) failure_rate,COALESCE(AVG(duration),0) average_duration FROM ai_call_logs WHERE user_id=?",(user_id,))[0]
    def admin_summary(self):
        totals=self.database.query("SELECT COUNT(*) calls,COALESCE(SUM(cost),0) cost,COALESCE(AVG(CASE WHEN success=0 THEN 1.0 ELSE 0 END),0) failure_rate,COALESCE(AVG(duration),0) average_duration FROM ai_call_logs")[0]
        by_model=self.database.query("SELECT provider,model,COUNT(*) calls,COALESCE(SUM(cost),0) cost,SUM(CASE WHEN success=0 THEN 1 ELSE 0 END) failures FROM ai_call_logs GROUP BY provider,model ORDER BY calls DESC")
        users=self.database.query("SELECT u.id,u.username,COALESCE(l.calls,0) calls,COALESCE(l.cost,0) cost,COALESCE(p.points_consumed,0) points_consumed FROM users u LEFT JOIN (SELECT user_id,COUNT(*) calls,SUM(cost) cost FROM ai_call_logs GROUP BY user_id) l ON l.user_id=u.id LEFT JOIN (SELECT user_id,SUM(CASE WHEN amount<0 THEN -amount ELSE 0 END) points_consumed FROM point_transactions GROUP BY user_id) p ON p.user_id=u.id ORDER BY calls DESC")
        return {"totals":totals,"by_model":by_model,"users":users}
