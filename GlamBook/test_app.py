import os,tempfile,unittest
from datetime import date,timedelta
folder=tempfile.TemporaryDirectory(); os.environ['DATABASE']=os.path.join(folder.name,'test.db'); os.environ['ADMIN_PASSWORD']='test-only'
from app import app,db
class Tests(unittest.TestCase):
    def setUp(self):
        self.c=app.test_client(); self.c.get('/')
        with app.app_context():
            with db(): db().execute('DELETE FROM appointments'); db().execute('DELETE FROM customers')
    def post(self,path,data):
        with self.c.session_transaction() as s: data['csrf']=s['csrf']
        return self.c.post(path,data=data,follow_redirects=True)
    def booking(self): return dict(name='Demo',email='demo@example.com',day=str(date.today()+timedelta(days=1)),time='10:00')
    def test_services(self): self.assertIn(b'Hair styling',self.c.get('/').data)
    def test_booking(self): self.assertIn(b'Booked',self.post('/book/1',self.booking()).data)
    def test_invalid(self): self.assertEqual(self.post('/book/1',{}).status_code,400)
    def test_conflict(self): self.post('/book/1',self.booking()); self.assertEqual(self.post('/book/1',self.booking()).status_code,409)
    def test_cancel(self): self.post('/book/1',self.booking()); self.assertIn(b'Canceled',self.post('/cancel',{}).data)
    def test_admin(self):
        self.assertEqual(self.c.get('/admin').status_code,302); self.post('/admin/login',{'password':'test-only'}); self.post('/admin',dict(name='Facial',description='Demo',price='50')); self.assertIn(b'Facial',self.c.get('/').data)
    def test_persistence(self):
        self.post('/book/1',self.booking());
        with app.app_context(): self.assertEqual(db().execute('SELECT count(*) FROM appointments').fetchone()[0],1)
if __name__=='__main__': unittest.main()
