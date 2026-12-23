CREATE DATABASE IF NOT EXISTS blood_donation_db;
USE blood_donation_db;

CREATE TABLE IF NOT EXISTS users (
    User_ID INT AUTO_INCREMENT PRIMARY KEY,
    First_Name VARCHAR(50) NOT NULL,
    Last_Name VARCHAR(50) NOT NULL,
    Email VARCHAR(100) NOT NULL UNIQUE,
    Password_Hash VARCHAR(255) NOT NULL,
    user_role ENUM('Donor', 'Requester', 'Coordinator', 'Medical Staff') NOT NULL,
    Phone VARCHAR(20),
    Date_of_Birth DATE
);


CREATE TABLE IF NOT EXISTS donor_profile (
    DONOR_ID INT AUTO_INCREMENT PRIMARY KEY,
     City ENUM(
        'Cairo',
        'Giza',
        'Alexandria',
        'Dakahlia',
        'Red Sea',
        'Beheira',
        'Fayoum',
        'Gharbia',
        'Ismailia',
        'Menoufia',
        'Minya',
        'Qalyubia',
        'New Valley',
        'Suez',
        'Aswan',
        'Assiut',
        'Beni Suef',
        'Port Said',
        'Damietta',
        'Sharqia',
        'South Sinai',
        'Kafr El Sheikh',
        'Matrouh',
        'Luxor',
        'Qena',
        'North Sinai',
        'Sohag'
    ),
    Blood_Type ENUM('A+', 'A-', 'B+', 'B-','AB+', 'AB-', 'O+', 'O-') NOT NULL,
    Availability_Status ENUM('Available', 'Unavailable'  ) DEFAULT 'Available',
    FOREIGN KEY (DONOR_ID) REFERENCES users(User_ID)
);



CREATE TABLE IF NOT EXISTS medical_form (
    Form_ID INT AUTO_INCREMENT PRIMARY KEY,
    Donor_ID INT NOT NULL,
    Current_Medications ENUM('Yes', 'No') NOT NULL,
    Previous_Illnesses ENUM('Yes', 'No') NOT NULL,
    Chronic_Diseases ENUM('Yes', 'No') NOT NULL,
    Previous_Surgeries ENUM('Yes', 'No') NOT NULL,
    Age_Eligibility ENUM('Yes', 'No') NOT NULL,
    Weight_Eligibility ENUM('Yes', 'No') NOT NULL,
    Recent_Blood_Donation ENUM('Yes', 'No') NOT NULL,
    Blood_Disorders ENUM('Yes', 'No') NOT NULL,
    Recent_Dental_Procedures ENUM('Yes', 'No') NOT NULL,
    Review_Status ENUM( 'Pending','Approved','Rejected'  ) DEFAULT 'Pending',
    FOREIGN KEY (Donor_ID) REFERENCES donor_profile(DONOR_ID)
);


CREATE TABLE IF NOT EXISTS blood_request (
    Request_ID INT AUTO_INCREMENT PRIMARY KEY,
    Requester_ID INT NOT NULL,
    Blood_Type ENUM(
        'A+', 'A-', 'B+', 'B-',
        'AB+', 'AB-', 'O+', 'O-'
    ) NOT NULL,
    Quantity INT NOT NULL,
     Location ENUM(
        'Cairo',
        'Giza',
        'Alexandria',
        'Dakahlia',
        'Red Sea',
        'Beheira',
        'Fayoum',
        'Gharbia',
        'Ismailia',
        'Menoufia',
        'Minya',
        'Qalyubia',
        'New Valley',
        'Suez',
        'Aswan',
        'Assiut',
        'Beni Suef',
        'Port Said',
        'Damietta',
        'Sharqia',
        'South Sinai',
        'Kafr El Sheikh',
        'Matrouh',
        'Luxor',
        'Qena',
        'North Sinai',
        'Sohag'
    ),
    Hospital_Name VARCHAR(150),
    Required_Date DATE,
    Request_Date DATETIME DEFAULT CURRENT_TIMESTAMP,
    Request_Status VARCHAR(30) DEFAULT 'Pending',

    FOREIGN KEY (Requester_ID) REFERENCES users(User_ID)
);


CREATE TABLE IF NOT EXISTS donor_response (
    Response_ID INT AUTO_INCREMENT PRIMARY KEY,
    Request_ID INT NOT NULL,
    Donor_ID INT NOT NULL,
    Response_Status ENUM('Pending','Accepted','Rejected' ) DEFAULT 'Pending',
    Response_Date DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (Request_ID) REFERENCES blood_request(Request_ID),
    FOREIGN KEY (Donor_ID)  REFERENCES donor_profile(DONOR_ID)
);


CREATE TABLE IF NOT EXISTS booking (
    Booking_ID INT AUTO_INCREMENT PRIMARY KEY,
    Response_ID INT NOT NULL,
    Appointment_Date DATETIME DEFAULT CURRENT_TIMESTAMP,
     Booking_Status ENUM('Pending','Confirmed', 'Rejected', 'Cancelled' ) DEFAULT 'Pending',
    Donation_Status ENUM(  'Not_Started',  'In_Progress', 'Completed', 'Cancelled') DEFAULT 'Not_Started',

    FOREIGN KEY (Response_ID) REFERENCES donor_response(Response_ID)
);

-- Display all tables in the database
SHOW TABLES;

-- Display the structure, columns, data types, and keys of each table
DESCRIBE users;
DESCRIBE donor_profile;
DESCRIBE medical_form;
DESCRIBE blood_request;
DESCRIBE donor_response;
DESCRIBE booking;

-- Display and review all foreign key relationships and constraints in the database
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'blood_donation_db'
AND REFERENCED_TABLE_NAME IS NOT NULL
ORDER BY TABLE_NAME;


-- Display all primary key, foreign key, and unique constraints

SELECT
    TABLE_NAME,
    CONSTRAINT_NAME,
    CONSTRAINT_TYPE
FROM information_schema.TABLE_CONSTRAINTS
WHERE TABLE_SCHEMA = 'blood_donation_db'
ORDER BY TABLE_NAME, CONSTRAINT_TYPE;


-- Create a view to display donor information

CREATE OR REPLACE VIEW donor_details_view AS
SELECT
    u.User_ID,
    u.First_Name,
    u.Last_Name,
    u.Email,
    d.City,
    d.Blood_Type,
    d.Availability_Status
FROM users u JOIN donor_profile d ON u.User_ID = d.DONOR_ID;

SELECT * FROM donor_details_view;
