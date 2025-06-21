from flask import request,render_template,redirect,url_for,flash,Blueprint,Response,jsonify
from werkzeug.security import generate_password_hash,check_password_hash
from Application.model import db,User,Parking_lot,Parking_spot,Reserved_spot,Spot_data
from flask_restful import Api,abort,Resource,reqparse,fields,marshal_with
import pandas as pd
from datetime import datetime,timezone
import os

auth=Blueprint('auth',__name__)
main=Blueprint('main',__name__)

auth_api=Api(auth)
main_api=Api(main)


def get_data():
    data={}
    if request.is_json:
        data.update(request.json)
    else:
        data.update(request.form.to_dict())
        
    return data


#first set_up Authentication routes
'''@auth.route('/login',methods=['POST','GET'])
def login():
    if request.method=='POST':
        email=request.form.get('email')
        password=request.form.get('password')
    
        #search for user in database
        user=User.query.filter_by(email=email).first()
        #print(check_password_hash(user.password,password))
        if user:#if either the user not exist or the entered password is wrong then flash massage
            if check_password_hash(user.password,password):
                if user.role=='Admin':
                    return redirect(url_for('main.admin_dashboard'))
                
                return redirect(url_for('main.dashboard',id=user.id))
            flash('Wrong Password','error')
            return redirect(url_for('auth.login'))
        flash('user not exist','error')
        return redirect(url_for('auth.login'))
    return render_template('login.html')'''

class Login(Resource):
    def get(self):
        return Response(render_template('login.html'),mimetype='text/html')
    def post(self):
        parser=reqparse.RequestParser()
        parser.add_argument('email', type=str,required=True,location='form')
        parser.add_argument('password', type=str,required=True,location='form')

        arg=parser.parse_args()
        #for none input
        if '' in arg.values():
            flash('Please enter login detailes')
        user=User.query.filter_by(email=arg['email']).first()
        if user:
            if check_password_hash(user.password,arg['password']):
                if user.role=='Admin':
                    #return to admin dashboard
                    return redirect(url_for('main.admin'))
                #return to user dashboard
                return redirect(url_for('main.user_dashboard',user_id=user.id))
            #wrong password
            flash('Wrong password')
            return redirect(url_for('auth.login'))
        #user don't exist
        flash("USer don't exist")
        return redirect(url_for('auth.register'))






class Register(Resource):
    
    def get(self):
        return Response(render_template('register.html'),mimetype='text/html')
    def post(self):
        parser=reqparse.RequestParser()
        parser.add_argument('email', type=str,required=True,location='form')
        parser.add_argument('name',type=str,required=True,location='form')
        parser.add_argument('password', type=str,required=True,location='form')
        parser.add_argument('contact',type=str,required=True,location='form')

        arg=parser.parse_args()
        #for none input
        if '' in arg.values():
            flash('Please enter the value')
            return redirect(url_for('auth.register'))
        user=User.query.filter_by(email=arg['email']).first()
        #check if user already exist
        if user:
            flash('User already exit')
            return redirect(url_for('auth.login'))
        hash_password=generate_password_hash(arg['password'],salt_length=16)
        user=User(name=arg['name'],email=arg['email'],password=hash_password,contact=arg['contact'])
        db.session.add(user)
        db.session.commit()
        flash('user successfully created')
        return redirect(url_for('auth.login'))










'''@auth.route('/register',methods=['POST','GET'])
def register():
    if request.method=='POST':
        name=request.form.get('name')
        email=request.form.get('email')
        password=request.form.get('password')
        print('successfully got data from the fomr')

        hash_pass=generate_password_hash(password,salt_length=16)
        print(hash_pass)
        
        #check if the user already exist
        user=User.query.filter_by(email=email).first()
        print(user)
        print('check user already exist')
        if user:
            flash('User Alredy exist','error')
            return redirect(url_for('auth.register'))
        #if user not exist means a new user
        print('creating user object')
        new_user=User(name=name,email=email,password=hash_pass)
        print('user object created')
        db.session.add(new_user)
        print('add in session')
        db.session.commit()
        flash('Registration successfull','success')
        return redirect(url_for('auth.login'))
    return render_template('register.html')'''


#set main routes
@main.route('/')
def home():
    return render_template('home.html')

@main.route('/dashboard/<id>',methods=['POST','GET'])
def dashboard(id):
    id=id
    user=User.query.filter_by(id=id).first()#user object
    reserved_by=user.spot.all()

    lots=Parking_lot.query.all()
    if request.method=='POST':
        release=request.form.get('release')#lot id
        park=request.form.get('park')
        add=request.form.get('add')#lot id
    
        if add:
            #lot id-->add
            
            spot=Parking_lot.query.filter_by(id=add).first().spots.filter_by(is_reserved=False).first()
        
            

            reserved=Reserved_spot(price_per_hour=spot.price_per_hour,spot_id=spot.id,user_id=user.id)
            
            
            
            db.session.add(reserved)
            db.session.flush()
            data=Spot_data(rspot_id=reserved.id,spot_id=reserved.spot_id,user_id=reserved.user_id)
            
            db.session.add(data)
            spot.is_reserved=True
            db.session.commit()
            return redirect(url_for('main.dashboard',id=id))
            '''elif release:
            rspot=Reserved_spot.query.filter_by(id=release).first()
            spot=Parking_spot.query.filter_by(id=release).first()
            data=rspot.data.all()[-1]
    
            db.session.execute(db.delete(Reserved_spot).where(Reserved_spot.id==rspot.id))

            data.ending_timestamp=datetime.now()
            
            spot.is_reserved=False
            db.session.commit()
            return redirect(url_for('main.dashboard',id=id))'''
        elif park:
            rspot=Reserved_spot.query.filter_by(id=park).first()
            print(rspot.parked)
            if rspot.parked==True:
                
                print('goinng in wrong loop')
                data=list(rspot.data)[-1]
            
                rspot.parked=False
                data.ending_timestamp=datetime.now()
                
                db.session.commit()
                return redirect(url_for('main.dashboard',id=id))
            else:
                print('creating track object')
                data=Spot_data(rspot_id=rspot.id,user_id=id,spot_id=rspot.spot_id,starting_timestamp=datetime.now())
                db.session.add(data)
                rspot.parked=True
                
                
                db.session.commit()
                return redirect(url_for('main.dashboard',id=id))
    return render_template('dashboard.html',lots=lots,reserved=reserved_by,id=id)

class Admin(Resource):
    def get(self):
        users=User.query.filter_by(role='user').all()
        lots=Parking_lot.query.all()
        return Response(render_template('admin_dashboard.html',users=users,lots=lots),mimetype='text/html')
    def post(self):
    
        data={}
        data['user']=[]
        users=User.query.filter_by(role='user').all()
        for user in users:
            data['user'].append(user.give_data())
        excel=pd.DataFrame(data)
        


class Lot(Resource):
    def get(self):
        parse=reqparse.RequestParser()
        parse.add_argument('lot_id',type=int,location='args')
        arg=parse.parse_args()
        lot=Parking_lot.query.filter_by(id=arg['lot_id']).first()
        return Response(render_template('lot.html',lot=lot),mimetype='text/html')

    def post(self):
        Data=get_data()
        Data['lot_id']=int(Data['lot_id'])

        lot=Parking_lot.query.filter_by(id=Data['lot_id']).first()
        db.session.delete(lot)
        db.session.commit()
        return redirect(url_for('main.admin'))




class Add_Lot(Resource):
    def get(self):
        return Response(render_template('add_lot.html'),mimetype='text/html')
    def post(self):

        Data=get_data()
      
        Data['pin_code']=int(Data['pin_code'])
        Data['avg_price']=int(Data['avg_price'])
        Data['max_spot']=int(Data['max_spot'])
        #check if usser input is none

        new_lot=Parking_lot(location=Data['location'],address=Data['address'],pin_code=Data['pin_code'],avg_price=Data['avg_price'],max_spot=Data['max_spot'])
        db.session.add(new_lot)
        db.session.flush()
        
        #now created spot as per the max spot
        for i in range(Data['max_spot']):
            new_spot=Parking_spot(price_per_hour=Data['avg_price'],lot_id=new_lot.id)
            db.session.add(new_spot)
        db.session.commit()
        return redirect(url_for('main.admin'))

       

class Delete_Lot(Resource):
    def post(self):
        parser=reqparse.RequestParser()
        parser.add_argument('lot_id',type=str,required=True,location='args')
        arg=parser.parse_args()
        lot=Parking_lot.query.filter_by(id=arg['lot_id']).first()
        spots=lot.spots.order_by(Parking_spot.id.asc()).all()
        for spot in spots:
            if spot.is_reserved:
                pass


        db.session.delete(lot)
        db.session.commit()
        return redirect(url_for('main.admin'))


class Add_Spot(Resource):
    def get(self):
        parser=reqparse.RequestParser()
        parser.add_argument('lot_id',type=str,location='args')
        arg=parser.parse_args()

        return Response(render_template('add_spot.html',lot_id=arg['lot_id']))
    def post(self):
        Data=get_data()
        Data['lot_id']=int(Data['lot_id'])
        Data['spot_number']=int(Data['spot_number'])
        
        lot=Parking_lot.query.filter_by(id=Data['lot_id']).first()
        for i in range(Data['spot_number']):
            
            new_spot=Parking_spot(price_per_hour=Data['price'],lot_id=Data['lot_id'])
            db.session.add(new_spot)
        count=0
        total_price=0
        for spot in lot.spots:
            count+=1
            total_price+=int(spot.price_per_hour)
        lot.avg_price=total_price//count
        lot.max_spot+=Data['spot_number']
        db.session.commit()
        if request.is_json:
            return {'message':'spot successfully created'}
        return redirect(url_for('main.lot',lot_id=lot.id))

class User_Dashboard(Resource):
    def get(self):
        parser=reqparse.RequestParser()
        parser.add_argument('user_id',type=str,location='args')
        arg=parser.parse_args()
        user=User.query.filter_by(id=arg['user_id']).first()
        user_spot=user.spot.all()
        lots=Parking_lot.query.all()
        return Response(render_template('dashboard.html',user=user,user_spot=user_spot,lots=lots))
    def post(self):
        Data=get_data()    
        #make a simple procedure to park in and park out
        reserved_spot=Reserved_spot.query.filter_by(id=Data['reserved_spot_id']).first()
        reserved_spot.parked=False
        data=reserved_spot.data.all()
        
        spot_data=data[-1]
        spot_data.ending_timestamp=datetime.now()
        db.session.flush()
        total_hours=abs(spot_data.starting_timestamp-spot_data.ending_timestamp).total_seconds()/3600
        price=reserved_spot.price_per_hour
        total_price=round(total_hours*price,2)
        
        spot_data.price_till_now=total_price
        db.session.commit()
        if request.is_json:
            print('request is json')
            return {'message':'parked out successfyly'}
        return redirect(url_for('main.user_dashboard',user_id=int(Data['user_id'])))



        

        
class Park(Resource):
    def get(self):
        parser=reqparse.RequestParser()
        parser.add_argument('user_id',type=str,location='args')
        parser.add_argument('reserved_spot_id',type=str,location='args')
        arg=parser.parse_args()
        reserved_spot=Reserved_spot.query.filter_by(id=arg['reserved_spot_id']).first()
        spot=reserved_spot.spot
        return Response(render_template('park.html',spot=spot,user_id=arg['user_id'],reserved_spot_id=arg['reserved_spot_id']),mimetype='text/html')
    
    def post(self):
        Data=get_data()
        Data['user_id']=int(Data['user_id'])
        Data['reserved_spot_id']=int(Data['reserved_spot_id'])
        Data['spot_id']=int(Data['spot_id'])
        Data['spot_price']=int(Data['spot_price'])
        reserved_spot=Reserved_spot.query.filter_by(id=Data['reserved_spot_id']).first()
        reserved_spot.vehicle_company=Data['vehicle_company']
        reserved_spot.vehicle_no_plate=Data['vehicle_no_plate']
        reserved_spot.parked=True
        spot_data=Spot_data(rspot_id=reserved_spot.id,spot_id=Data['spot_id'],user_id=Data['user_id'],vehicle_no_plate=Data['vehicle_no_plate'],vehicle_company=Data['vehicle_company'])
        db.session.add(spot_data)
        db.session.commit()
        return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))



class Release_Spot(Resource):
    def get(self):
        parser=reqparse.RequestParser()
        parser.add_argument('user_id',type=str,location='args')
        parser.add_argument('reserved_spot_id',type=str,location='args')
        arg=parser.parse_args()
        reserved_spot=Reserved_spot.query.filter_by(id=arg['reserved_spot_id']).first()
        spot=reserved_spot.spot
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        #calculate the total price
        start=spot_data[0]
        ending_timestamp=datetime.now()
        total_hours=abs(start.starting_timestamp-ending_timestamp).total_seconds()/3600
        price=reserved_spot.price_per_hour
        total_price=round(total_hours*price,1)
        
        return Response(render_template('release_spot.html',user_id=arg['user_id'],reserved_spot_id=arg['reserved_spot_id'],total_price=total_price,ending_timestamp=ending_timestamp),mimetype='text/html')
    def post(self):
        Data=get_data()
        Data['user_id']=int(Data['user_id'])
        Data['reserved_spot_id']=int(Data['reserved_spot_id'])
        Data['ending']=datetime.strptime(Data['ending'],'%Y-%m-%d %H:%M:%S.%f')
        #Data['price']=int(Data['price'])
        print(Data)
        reserved_spot=Reserved_spot.query.filter_by(id=Data['reserved_spot_id']).first()
        reserved_spot.ending_timestamp=Data['ending']
        spot=reserved_spot.spot
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        if  not reserved_spot.parked:
            reserved_spot.is_released=True
            reserved_spot.total_price=Data['price']
            spot.is_reserved=False
            data=spot_data[-1]
            price=round(
                ((abs(data.ending_timestamp-datetime.now()).total_seconds())/3600)*reserved_spot.price_per_hour,1
            )
            new_spot_data=Spot_data(rspot_id=reserved_spot.id,spot_id=spot.id,user_id=Data['user_id'],starting_timestamp=data.ending_timestamp,ending_timestamp=datetime.now(),price_till_now=price)
            db.session.add(new_spot_data)
            db.session.commit()
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        else:
            reserved_spot.is_released=True
            reserved_spot.total_price=Data['price']
            spot.is_reserved=False
            data=spot_data[-1]
            price=round(
                ((abs(data.starting_timestamp-datetime.now()).total_seconds())/3600)*reserved_spot.price_per_hour,1
            )
            data.price_till_now=price
            data.ending_timestamp=datetime.now()
            db.session.commit()
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))




class Book_Spot(Resource):
    def get(self):
        print('get request')
        parser=reqparse.RequestParser()
        parser.add_argument('lot_id',type=str,location='args')
        parser.add_argument('user_id',type=str,location='args')
        arg=parser.parse_args()
        lot=Parking_lot.query.filter_by(id=arg['lot_id']).first()
        spots_of_lot=lot.spots
        for spot in spots_of_lot:
            if spot.is_reserved==False:
                if spot:
                   spot_id=spot.id
                   location=lot.location
                   price=spot.price_per_hour
                   return Response(render_template('book_spot.html',lot_id=arg['lot_id'],user_id=arg['user_id'],spot_id=spot_id,location=location,price=price),mimetype='text/html')
                   
            
        flash('No avaible spot in this lot please choose other')
        return redirect(url_for('main.user_dashboard',user_id=arg['user_id']))
        
        
    def post(self):
       
        Data=get_data()
        Data['user_id']=int(Data['user_id'])
        Data['lot_id']=int(Data['lot_id'])
        Data['price_per_hour']=int(Data['price_per_hour'])
        
        
        spot=Parking_spot.query.filter_by(id=Data['spot_id']).first()
        reserved_spot=Reserved_spot(price_per_hour=Data['price_per_hour'],vehicle_no_plate=Data['vehicle_no_plate'],vehicle_company=Data['vehicle_company'],spot_id=Data['spot_id'],user_id=Data['user_id'])
        db.session.add(reserved_spot)
        db.session.flush()
        spot_data=Spot_data(rspot_id=reserved_spot.id,spot_id=spot.id,user_id=Data['user_id'],vehicle_no_plate=Data['vehicle_no_plate'],vehicle_company=Data['vehicle_company'])
        spot.is_reserved=True
        db.session.add(reserved_spot)
        db.session.add(spot_data)
        db.session.commit()
        return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))

class Profile(Resource):
    def get(self):
        parser=reqparse.RequestParser()
        parser.add_argument('user_id',type=str,location='args')
        arg=parser.parse_args()
        user=User.query.filter_by(id=arg['user_id']).first()
        data=user.spot.order_by(Reserved_spot.id.asc()).all()
        return Response(render_template('profile.html',user=user,data=data),mimetype='text/html')
    def post(self):
        Data=get_data()
        Data['user_id']=int(Data['user_id'])
        
        
        user=User.query.filter_by(id=Data['user_id']).first()
        
        if check_password_hash(user.password,Data['current_password']):
            print('current password is correct')
            hash_password=generate_password_hash(Data['new_password'],salt_length=16)
            user.password=hash_password
            db.session.commit()
            flash('password changed successfully')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        flash('wrong password')
        return redirect(url_for('main.profile',user_id=Data['user_id']))
    


        
        
            

            
            
        

            
            
            
                



        
#class Forget_Password(Resource):
#    def get(self):


'''@main.route('/user_info/<id>')
def user_info(id):
    id=id
    user=User.query.filter_by(id=id).first()
    data=user.data
    print(data)
    return render_template('user_info.html',data=data,user=user)

@main.route('/payment',methods=['POST','GET'])
def payment():
    id=request.form.get('id')
    spot=request.form.get('spot')
    rspot=Reserved_spot.query.filter_by(id=spot).first()
    user=User.query.filter_by(id=id).first()
    data=user.data.filter_by(rspot_id=spot).all()
    price_of_spot=rspot.price_per_hour
    total_hours=0
    start=(data[0]).starting_timestamp
    end=datetime.now()
    total_hours+=abs(start-end).total_seconds()/3600
    
        
    if request.method=='POST':
        print(data[-1])
        data[-1].total_price=price_of_spot*total_hours
        spot=rspot.spot
        spot.is_reserved=False
        db.session.delete(rspot)
        db.session.commit()
        return redirect(url_for('main.dashboard',id=id))

    return render_template('payment.html',id=id,spot=spot,price=price_of_spot*total_hours)'''

#auth=Blueprint('auth',__name__)
#main=Blueprint('main',__name__)
#auth_api=Api(auth)
#main_api=Api(main)
auth_api.add_resource(Login,'/login')
auth_api.add_resource(Register,'/register')
main_api.add_resource(Admin,'/admin')
main_api.add_resource(Lot,'/lot')
main_api.add_resource(Add_Lot,'/add_lot')
main_api.add_resource(Delete_Lot,'/delete_lot')
main_api.add_resource(Add_Spot,'/add_spot')
main_api.add_resource(User_Dashboard,'/user_dashboard')
main_api.add_resource(Book_Spot,'/book_spot')
main_api.add_resource(Park, '/park')
main_api.add_resource(Release_Spot,'/release_spot')
main_api.add_resource(Profile,'/profile')
