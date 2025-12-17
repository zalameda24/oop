CREATE DATABASE IF NOT EXISTS ipt_project;
USE ipt_project;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    firstname VARCHAR(100) NOT NULL,
    middlename VARCHAR(100),
    lastname VARCHAR(100) NOT NULL,
    birthday DATE,
    age INT,
    contact VARCHAR(20),
    email VARCHAR(100) UNIQUE NOT NULL,
    usertype ENUM('admin', 'user') DEFAULT 'user',
    status ENUM('active', 'inactive') DEFAULT 'active',
    game_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

INSERT INTO users (username, password, firstname, lastname, email, usertype, status) 
VALUES ('admin', 'scrypt:32768:8:1$...', 'Admin', 'User', 'admin@example.com', 'admin', 'active');


CREATE TABLE IF NOT EXISTS game_scores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    score INT NOT NULL DEFAULT 0,
    level INT NOT NULL DEFAULT 1,
    coins INT NOT NULL DEFAULT 0,
    enemies INT NOT NULL DEFAULT 0,
    deaths INT NOT NULL DEFAULT 0,
    time INT NOT NULL DEFAULT 0,
    date DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_score (score DESC),
    INDEX idx_name (name),
    INDEX idx_date (date DESC)
);