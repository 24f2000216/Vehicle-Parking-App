#  Parking Management System

## Project Overview
The Parking Management is a Fully Scaled Web App for Managing The Parking Spot Within Different Lot and Helping User to Get a Parking Spot For Parking a Four-Wheeler Vehicle.
## Key Feature
- Registration And Login (Role-Based Access)
- User Can Have Multiple Parking Spot in Multiplt Lot
- Secure Password Hasing
- Admin Is the Super User and Have Fully Control Over The Parking Space
- Admin Can Perfore CURD Operation on Lot
## Technologies Used
|Category|Tools|
|--------|-----|
|Backend|Flask|
|Frotend|Html5,CSS|
|Database|SQlite|
|Password-Hashing|werkzeug.security|
|Security|Flask-Security|
|Mail|FLask-MAil|

## Milestones
### Core Requirement (6 Milestones)
- Milestone: Database Models and Schema Setup
- Milestone: Authentication and Role-Based Access
- Milestone: User Dashboard and Reservation/Parking System
- Milestone: Reservation/Parking History and Summary
- Milestone: Slot Time Calculation and Parking Cost
### Recommended/Optional Enhancement (6 Milestones)
- Milestone: Search functionality for Admin
- Milestone: API Integration
- Milestone: Charts and Visualization
- Milestone: Frontend and Backend Validation
- Milestone: Responsive UI and Styling
- Milestone: Flask Login Integration and Security

## Folder Structure
<pre>
---Parking_app
        |   .env
        |   .gitignore
        |   app.py
        |   
        +---Application
        |       config.py        
        |       controller.py    
        |       model.py
        |
        +---static
        |   +---CSS
        |   |       alert.css
        |   |       base2.css
        |   |       form.css
        |   |       home.css
        |   |       info.css
        |   |       login.css
        |   |       password.css
        |   |       profile.css
        |   |       register.css
        |   |       search.css
        |   |       style.css
        |   |       user.css
        |   |       verify.css
        |   |
        |   \---Images
        |           download.jpg
        |           home.png
        |           login1.png
        |           login2.png
        |           no.png
        |           small.png
        |
        \---templates
            +---Admin
            |       admin_dashboard.html
            |       admin_lot.html
            |       admin_spot.html
            |       search.html
            |
            +---Basic
            |       home.html
            |       login.html
            |       register.html
            |
            +---Info
            |       spot_info.html
            |       user_info.html
            |
            +---Layouts
            |       admin.html
            |       base.html
            |       base2.html
            |       dashboard.html
            |       form.html
            |
            +---Lot
            |       add_lot.html
            |       edit_lot.html
            |       lot.html
            |
            +---Password
            |       forget_password.html
            |       forget_password_otp.html
            |       forget_password_verification.html
            |       password.html
            |
            +---Spot
            |       book_spot.html
            |       park.html
            |       park_in.html
            |       release_spot.html
            |       spot.html
            |
            +---User
            |       profile.html
            |       user_dashboard.html
            |
            \---Verification
                    opt.html
                    verification.html
</pre>
## Example For ER-Diagram
[Click Here](https://drive.google.com/file/d/1YS_lWvpiwZCCQ9cox_jqWNgSt6D7flcm/view?usp=sharing) To View The ER-Diagram