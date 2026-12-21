import os,tempfile,unittest
from datetime import date,timedelta
from werkzeug.security import generate_password_hash
from app import app
class Smoke(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as d:
   os.environ['DATABASE']=d+'/test.db'; os.environ['ADMIN_PASSWORD_HASH']=generate_password_hash('test-only')
   c=app.test_client()
   for p in ('/','/destinations','/vehicles','/packages','/transfers','/about','/contact','/book','/admin'):
    self.assertEqual(c.get(p).status_code,200,p)
   def post(p,**kw):
    with c.session_transaction() as s:kw['_csrf']=s['csrf']
    return c.post(p,data=kw)
   self.assertEqual(c.post('/book',data={}).status_code,400)
   self.assertEqual(post('/admin',action='login',password='test-only').status_code,303)
   self.assertEqual(c.get('/admin').status_code,200)
   self.assertEqual(post('/admin',action='settings',json='{"whatsapp":"+919876543210"}').status_code,303)
   self.assertEqual(post('/book',name='Test',email='test@example.com',mobile='+12025550123',pickup='Shillong',destination='Dawki',date=str(date.today()+timedelta(days=1)),time='09:00',days='1',passengers='2',vehicle='Sedan').status_code,303)
   self.assertIn(b'wa.me/919876543210',c.get('/received').data)
   self.assertIn(b'test@example.com',c.get('/admin').data)
   self.assertEqual(post('/admin',action='status',id='1',status='Replied').status_code,303)
   self.assertIn(b'UTC \xc2\xb7 Replied',c.get('/admin').data)
   self.assertEqual(post('/admin',action='logout').status_code,303)
   self.assertNotIn(b'test@example.com',c.get('/admin').data)
if __name__=='__main__':unittest.main()
