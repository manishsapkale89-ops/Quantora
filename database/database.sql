-- Create Database
CREATE DATABASE quantora_db;

-- Use Database
USE quantora_db;

-- Posts Table
CREATE TABLE posts (
    post_id INT AUTO_INCREMENT PRIMARY KEY,
    platform VARCHAR(20),
    title VARCHAR(255),
    description TEXT,
    views INT,
    likes INT,
    comments_count INT,
    shares INT,
    saves INT,
    retention_rate FLOAT,
    upload_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Comments Table
CREATE TABLE comments (
    comment_id INT AUTO_INCREMENT PRIMARY KEY,
    post_id INT,
    comment_text TEXT,
    FOREIGN KEY (post_id) REFERENCES posts(post_id)
);

-- Predictions Table

CREATE TABLE predictions (
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    post_id INT,
    sentiment VARCHAR(20),
    virality_score FLOAT,
    prediction VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES posts(post_id)
);