from flask import request,render_template,redirect,url_for,flash,Blueprint,Response,jsonify,send_file
from werkzeug.security import generate_password_hash,check_password_hash
from Application.model import db,User,Parking_lot,Parking_spot,Reserved_spot,Spot_data
from flask_restful import Api,abort,Resource,reqparse,fields,marshal_with
import pandas as pd
from datetime import datetime,timezone
from io import BytesIO

auth=Blueprint('auth',__name__)
main=Blueprint('main',__name__)

auth_api=Api(auth)
main_api=Api(main)


def get_data():
    data={}
    if request.is_json:
        data.update(request.json)
    else:
        data.update(request.args.to_dict())
        data.update(request.form.to_dict())
        
    return data


#first set_up Authentication routes

class Login(Resource):
    def get(self):
        return Response(render_template('login.html'),mimetype='text/html')
    def post(self):
        data=get_data()
        #for none input
        if None in data.values():
            return flash('Please Check Entered Details')
        
        user=User.query.filter_by(email=data['email'],name=data['name']).first()
        if user:
            if check_password_hash(user.password,data['password']):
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
        data=get_data()
        #for none input
        if None in data.values():
            return flash('Please Check Entered Details')
        
        user=User.query.filter_by(email=data['email']).first()
        
        #check if user already exist
        if user:
            flash('User already exit')
            if request.is_json:
                return jsonify({"message":'User Already Exist'})
            return redirect(url_for('auth.login'))
        hash_password=generate_password_hash(data['password'],salt_length=16)
        user=User(name=data['name'],email=data['email'],password=hash_password,contact=data['contact'],address=data['address'],pincode=data['pincode'])
        db.session.add(user)
        db.session.commit()
        if request.is_json:
            return jsonify({"message":'User is created'})
        flash('user successfully created')
        return redirect(url_for('auth.login'))

class Home(Resource):
    def get(self):
        return Response(render_template('home.html'),mimetype='text/html')   



class Admin(Resource):
    def get(self):
        users=User.query.filter_by(role='user').all()
        Total_users=len(users)
        Total_lots=len(Parking_lot.query.all())
        Total_spots=len(Parking_spot.query.all())
        Total_reserved_spot=len(Reserved_spot.query.all())
        
        return Response(render_template('admin_dashboard.html',users=users,Total_users=Total_users,Total_lots=Total_lots,Total_spots=Total_spots,Total_reserved_spot=Total_reserved_spot),mimetype='text/html')
    def post(self):
        data=get_data()
        key=data['search']
        return redirect(url_for('main.search',key=key))

class Admin_Lot(Resource):
    def get(self):
        lots=Parking_lot.query.all()
        return Response(render_template('admin_lot.html',lots=lots),mimetype='text/html')
    def post(self):
        data=get_data()
        key=data['search']
        return redirect(url_for('main.search',key=key))
class Admin_Spot(Resource):
    def get(self):
        lots=Parking_lot.query.all()
        return Response(render_template('admin_spot.html',lots=lots),mimetype='text/html')
    def post(self):
        data=get_data()
        key=data['search']
        return redirect(url_for('main.search',key=key))

class Book(Resource):
    def post(self):
        data=get_data()
        if None in data.values():
            return flash('Please Check Entered Details')
        

        spot=Parking_spot.query .filter_by(id=data['spot_id']).first()
        
        if spot.is_booked:
            spot.is_booked=False
            flash('Spot is Released')
            if request.is_json:
                return jsonify({'message':'Spot is Released'})
        else:
            spot.is_booked=True
            flash('Spot is Alloted')
            if request.is_json:
                return jsonify({'message':'Spot is Alloted'})
        db.session.commit()
        return redirect(url_for('main.admin_spot'))


class Book_Spot(Resource):
    def post(self):
       
        Data=get_data()
        Data['user_id']=int(Data['user_id'])
        Data['lot_id']=int(Data['lot_id'])
        lot=Parking_lot.query.filter_by(id=Data['lot_id']).first()
        spots=lot.spots.all()
        
        for avspot in spots:
            
            if not avspot.is_reserved and not avspot.is_booked:
                
                spot=avspot
                
                reserved_spot=Reserved_spot(price_per_hour=spot.price_per_hour,spot_id=spot.id,user_id=Data['user_id'])
                db.session.add(reserved_spot)
                db.session.flush()
                spot_data=Spot_data(rspot_id=reserved_spot.id,spot_id=spot.id,user_id=Data['user_id'])
                spot.is_reserved=True
                db.session.add(reserved_spot)
                db.session.add(spot_data)
                db.session.commit()
                if request.is_json:
                    flash('Spot is Booked')
                    return jsonify({'message':'Spot is Booked'})
                return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))

        flash('No available Spot in the given lot')
        return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
            


#extra functionality classes  


class Search(Resource):
    def get(self):
        data=get_data()
        
        users=User.query.filter_by(name=data['key']).all()
        lots=Parking_lot.query.filter_by(location=data['key']).all()
        spot=Parking_spot.query.filter_by(id=data['key']).first()

    

        return Response(render_template('search.html',users=users,lots=lots,spot=spot))
class Download(Resource):
    def post(self):
        data={}
        data['name']=[]
        data['email']=[]
        data['Contact details']=[]
        data['registration date']=[]
        data['registration time']=[]
        users=User.query.filter_by(role='user').all()
        for user in users:
            details=user.give_data()
            data['name'].append(details['Name'])
            data['email'].append(details['Email'])
            data['Contact details'].append(details['Contact Details'])
            data['registration date'].append(details['Registered Data'])
            data['registration time'].append(details['Registered Time'])
        print(data)
        csv=pd.DataFrame(data)
        Data=csv.to_csv(index=False).encode('utf-8-sig')
        result=BytesIO()
        result.write(Data)
        
        result.seek(0)
        return send_file(result,as_attachment=True,download_name='result.csv',mimetype='text/csv')

        

# lot classes  


class Lot(Resource):
    def get(self):
        parse=reqparse.RequestParser()
        parse.add_argument('lot_id',type=int,location='args')
        arg=parse.parse_args()
        lot=Parking_lot.query.filter_by(id=arg['lot_id']).first()
        return Response(render_template('lot.html',lot=lot),mimetype='text/html')


class Edit_Lot(Resource):
    def get(self):
        data=get_data()
        lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
        return Response(render_template('edit_lot.html',lot=lot),mimetype='text/html')
    def post(self):
        Data=get_data()

        Data['lot_id']=int(Data['lot_id'])
        Data['spot']=int(Data['spot'])
        Data['price']=int(Data['price'])
        
        lot=Parking_lot.query.filter_by(id=Data['lot_id']).first()
        for i in range(Data['spot']):
            new_spot=Parking_spot(price_per_hour=Data['price'],lot_id=Data['lot_id'])
            db.session.add(new_spot)
        count=0
        total_price=0
        for spot in lot.spots:
            count+=1
            total_price+=int(spot.price_per_hour)
        lot.avg_price=total_price//count
        lot.max_spot+=Data['spot']
        db.session.commit()
        if request.is_json:
            return {'message':'spot successfully created'}
        return redirect(url_for('main.lot',lot_id=lot.id))



class Add_Lot(Resource):
    def get(self):
        return Response(render_template('add_lot.html'),mimetype='text/html')
    def post(self):

        Data=get_data()
      
        Data['pincode']=int(Data['pincode'])
        Data['price']=int(Data['price'])
        Data['spot']=int(Data['spot'])
        #check if usser input is none
        if None in Data.values():
            flash('Pleasae Check Entered Details')

        new_lot=Parking_lot(location=Data['location'],address=Data['address'],pin_code=Data['pincode'],avg_price=Data['price'],max_spot=Data['spot'])
        db.session.add(new_lot)
        db.session.flush()
        
        #now created spot as per the max spot
        for i in range(Data['spot']):
            new_spot=Parking_spot(price_per_hour=Data['price'],lot_id=new_lot.id)
            db.session.add(new_spot)
        db.session.commit()
        if request.is_json:
            return jsonify({'message':'Lot is Successfully created'})
        return redirect(url_for('main.admin_lot'))

       

class Delete_Lot(Resource):
    def post(self):
        data=get_data()
        lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
        for spot in lot.spots:
            if spot.is_reserved:
                if request.is_json:
                    return jsonify({'message':'The Lot is Currently in USe'})
                flash('The Lot is Currently in Use')
                return redirect(url_for('main.admin'))
        db.session.delete(lot)
        db.session.commit()
        return redirect(url_for('main.admin'))


#spots class

class Spot(Resource):
    def get(self):
        data=get_data()
        spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
        lot=spot.lot
        rspot=spot.reserved.first()
        

        return Response(render_template('spot.html',spot=spot,lot=lot),mimetype='text/html')
class Delete_Spot(Resource):
    def post(self):
        
        data=get_data()
        spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
        if spot.is_reserved:
            if request.is_json:
                return jsonify({'message':'Spot is Currently in Use'})
            flash('Spot Currently in Use')
            return redirect(url_for('main.admin_spot'))
        lot=spot.lot
        lot.avg_price=((int(lot.avg_price)*int(lot.max_spot))-int(spot.price_per_hour))/(int(lot.max_spot)-1)
        lot.max_spot-=1
        db.session.delete(spot)
        db.session.commit()
        return redirect(url_for('main.admin_spot'))
    

#user dashboard 

class User_Dashboard(Resource):
    def get(self):
        data=get_data()
        
        user=User.query.filter_by(id=data['user_id']).first()
        user_spot=user.spot.all()
        lots=Parking_lot.query.all()
        return Response(render_template('user_dashboard.html',user=user,user_spot=user_spot,lots=lots))




        

#parking records
        
class Park(Resource):
    def get(self):
        data=get_data()
        reserved_spot=Reserved_spot.query.filter_by(id=data['reserved_spot_id']).first()
        spot=reserved_spot.spot
        if reserved_spot.parked:
           
           return Response(render_template('park.html',spot=spot,user_id=data['user_id'],rspot=reserved_spot),mimetype='text/html')
        else:
            return Response(render_template('park_in.html',spot=spot,user_id=data['user_id'],reserved_spot_id=data['reserved_spot_id']),mimetype='text/html')
    
    def post(self):
        Data=get_data()
        Data['user_id']=int(Data['user_id'])
        Data['reserved_spot_id']=int(Data['reserved_spot_id'])
        Data['spot_id']=int(Data['spot_id'])
    

        reserved_spot=Reserved_spot.query.filter_by(id=Data['reserved_spot_id']).first() 
        user=User.query.filter_by(id=Data['user_id']).first()

        if not reserved_spot.parked:
            Data['spot_price']=int(Data['spot_price'])
            reserved_spot.vehicle_company=Data['vehicle_company']
            reserved_spot.vehicle_no_plate=Data['vehicle_no_plate']
            reserved_spot.parked=True
            spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
            data=spot_data[-1]
            data.vehicle_company=Data['vehicle_company']
            data.vehicle_no_plate=Data['vehicle_no_plate']
        
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Parked Successfully'})
            flash('Parked successfully')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        else:
            reserved_spot.parked=False
        
            data=reserved_spot.data.all()
        
            spot_data=data[-1]
            spot_data.ending_timestamp=datetime.now()
            db.session.flush()
            total_hours=abs(spot_data.starting_timestamp-spot_data.ending_timestamp).total_seconds()/3600
            price=reserved_spot.price_per_hour
            total_price=round(total_hours*price,2)
        
            spot_data.price_till_now=total_price
            new_spot_data=Spot_data(rspot_id=reserved_spot.id,user_id=user.id,spot_id=reserved_spot.spot_id)
            db.session.add(new_spot_data)
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Parked Out Succesfully'})
            flash('Parked Out Successfully')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))




class Release_Spot(Resource):
    def get(self):
        data=get_data()
        print(data['user_id'])
        print('get request')
        print(data.keys())
        print(data.values())
        reserved_spot=Reserved_spot.query.filter_by(id=data['reserved_spot_id']).first()
        spot=reserved_spot.spot
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        #calculate the total price
        starting=spot_data[0]
        start=starting.starting_timestamp.date()
        ending_timestamp=datetime.now()
        end=ending_timestamp.date()
        total_hours=abs(starting.starting_timestamp-ending_timestamp).total_seconds()/3600
        price=reserved_spot.price_per_hour
        total_price=round(total_hours*price,1)
        
        return Response(render_template('release_spot.html',user_id=data['user_id'],reserved_spot_id=data['reserved_spot_id'],total_price=total_price,ending_timestamp=ending_timestamp,start=start,end=end,address=spot.lot.address),mimetype='text/html')
    def post(self):
        Data=get_data()
        
        Data['reserved_spot_id']=int(Data['reserved_spot_id'])
        
        Data['ending']=datetime.strptime(Data['ending'],'%Y-%m-%d %H:%M:%S.%f')
        #Data['price']=int(Data['price'])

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
                ((abs(data.starting_timestamp-Data['ending']).total_seconds())/3600)*reserved_spot.price_per_hour,1
            )
            data.price_till_now=price
            data.ending_timestamp=Data['ending']
            db.session.commit()
            print(Data['user_id'])
            if request.is_json:
                return jsonify({'message':'Spot Released Successfully'})
            flash('Spot Relesed Successfully')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        else:
            reserved_spot.is_released=True
            reserved_spot.total_price=Data['price']
            spot.is_reserved=False
            data=spot_data[-1]
            price=round(
                ((abs(data.starting_timestamp-Data['ending']).total_seconds())/3600)*reserved_spot.price_per_hour,1
            )
            data.price_till_now=price
            data.ending_timestamp=Data['ending']
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Spot Released Successfully'})
            flash('Spot Relesed Successfully')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))





        
        
    
        

class Profile(Resource):
    def get(self):
        data=get_data()
        user=User.query.filter_by(id=data['user_id']).first()
    
        return Response(render_template('profile.html',user=user),mimetype='text/html')
class Password(Resource):
    def get(self):
        data=get_data()
        user=User.query.filter_by(id=data['user_id']).first()

    
        return Response(render_template('password.html',user=user),mimetype='text/html')
    def post(self):
        Data=get_data()
        
        
        
        user=User.query.filter_by(id=Data['user_id']).first()
        
        if check_password_hash(user.password,Data['current_password']):
            
            hash_password=generate_password_hash(Data['new_password'],salt_length=16)
            user.password=hash_password
            db.session.commit()
            flash('password changed successfully')
            if request.is_json:
                return jsonify({'message':'Password Changed Successfully'})
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        flash('wrong password')
        if request.is_json:
            return jsonify({'message':'Please Check Entered Detailes'})
        
        return redirect(url_for('main.profile',user_id=Data['user_id']))
    
class User_Info(Resource):
    def get(self):
        data=get_data()
        user=User.query.filter_by(id=data['user_id']).first()
        reserved_spot=user.spot.order_by(Reserved_spot.id.asc()).all()
        
        return Response(render_template('user_info.html',user=user,reserved_spot=reserved_spot),mimetype='text/html')
  
class Chart(Resource):
    def get(self):
        #user vs no of their reserved_spot
        data1={}
        data1['lables']=[]
        data1['values']=[]
        users=User.query.filter_by(role='user').all()
        for user in users:
            data1['lables'].append(user.name)
            data1['values'].append(len(user.spot.all()))
        # active vs inactive users
        data4={}
        data4['inactive']=[]
        data4['active']=[]
        active_user=User.query.filter_by(role='user' ,is_active=True).all()
        inactive_user=User.query.filter_by(role='user' ,is_active=False).all()
        data4['active']=len(active_user)
        data4['inactive']=len(inactive_user)
        print(data4)
 

        #no of spot per parking_lot
        data2={}
        data2['lot']=[]
        data2['spot']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data2['lot'].append(lot.id)
            data2['spot'].append(len(lot.spots.all()))
        print(data2)


        # no of reserved_spot per perking_lot
        data3={}
        data3['lot']=[]
        data3['reserved_spot']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data3['lot'].append(lot.id)
            count=0
            for spot in lot.spots:
                if spot.is_reserved:
                    count+=1
            
            data3['reserved_spot'].append(count)
        print(data3)


        #income coming from per lot
        data5={}
        data5['lot']=[]
        data5['income']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data5['lot'].append(lot.id)
            spots=lot.spots.all()
            count=0
            for spot in spots:
                if spot.is_reserved :
                    print('spot is reserved')
                    rspot=spot.reserved.first()
                    start=rspot.starting_timestamp
                    if rspot.is_released:
                        count+=rspot.total_price
                    else:
                        price=round(
                            (((abs(start-datetime.now())).total_seconds())/3600)*rspot.price_per_hour,1
                        )
                        count+=price
            data5['income'].append(count)

        print(data5)
        data6={}
        data6['lot']=[]
        data6['avg_price']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data6['lot'].append(lot.id)
            data6['avg_price'].append(lot.avg_price)
        data={'chart1':data1,'chart2':data2,'chart3':data3,'chart4':data4,'chart5':data5,'chart6':data6}
        return jsonify(data)

class Spot_Info(Resource):
    def get(self):
        data=get_data()
        spot=Reserved_spot.query.filter_by(spot_id=data['spot_id']).first()
        lot=Parking_spot.query.filter_by(id=data['spot_id']).first().lot
        if not spot:
            flash('Spot is Not Reserved Till Now')
            return redirect(url_for('main.admin_spot'))
        spot=spot.data.all()
        

        
        print(spot,lot,sep=',')
        return Response(render_template('spot_info.html',rspots=spot,lot=lot),mimetype='text/html')





        
        
            

            
            
        

            
            
            
                



        
#class Forget_Password(Resource):
#    def get(self):

#auth=Blueprint('auth',__name__)
#main=Blueprint('main',__name__)
#auth_api=Api(auth)
#main_api=Api(main)
auth_api.add_resource(Login,'/login')
auth_api.add_resource(Register,'/register')
main_api.add_resource(Home,'/')
main_api.add_resource(Admin,'/admin')
main_api.add_resource(Admin_Lot,'/admin_lot')
main_api.add_resource(Admin_Spot,'/admin_spot')
main_api.add_resource(Book,'/book')
main_api.add_resource(Lot,'/lot')
main_api.add_resource(Add_Lot,'/add_lot')
main_api.add_resource(Delete_Lot,'/delete_lot')
main_api.add_resource(Edit_Lot,'/edit_lot')
main_api.add_resource(User_Dashboard,'/user_dashboard')
main_api.add_resource(Book_Spot,'/book_spot')
main_api.add_resource(Park, '/park')
main_api.add_resource(Release_Spot,'/release_spot')
main_api.add_resource(Profile,'/profile')
main_api.add_resource(Password,'/password')
main_api.add_resource(Search,'/search')
main_api.add_resource(Spot,'/spot')
main_api.add_resource(Delete_Spot,'/delete_spot')
main_api.add_resource(User_Info,'/user_info')
main_api.add_resource(Spot_Info,'/spot_info')
main_api.add_resource(Chart,'/chart')
