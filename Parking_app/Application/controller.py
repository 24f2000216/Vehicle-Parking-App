from flask import request,render_template,redirect,url_for,flash,Blueprint
from werkzeug.security import generate_password_hash,check_password_hash
from Application.model import db,User

auth=Blueprint('auth',__name__)
main=Blueprint('main',__name__)

#first set_up Authentication routes
@auth.route('/login',methods=['POST','GET'])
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
                    return redirect(url_for('main.admin'))
                return redirect(url_for('main.dashboard'))
            flash('Wrong Password','error')
            return redirect(url_for('auth.login'))
        flash('user not exist','error')
        return redirect(url_for('auth.login'))
    return render_template('login.html')

@auth.route('/register',methods=['POST','GET'])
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
    return render_template('register.html')


#set main routes
@main.route('/')
def home():
    return render_template('home.html')

@main.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@main.route('/admin')
def admin():
    return render_template('admin.html')