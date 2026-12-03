-- NU nano 8.4                                                                                                                                                                                                                                                                                                                                                                                                              biblioteca.sql
-- UAGM - CPEN_455
-- Final Project -> Group 8

create database if not exists biblioteca_uagm;
use biblioteca_uagm;

create table user (
        id              int auto_increment,
        name            varchar(100) not null,
        address         varchar(100) not null,
        phone_number    varchar(20) not null,
        password        varchar(255) not null,
        email           varchar(100) not null unique,
        salt            varbinary(16) not null,
        role            enum('student', 'employee', 'admin') not null default 'student',
        primary key (id)
);

create table author (
        author_id       int auto_increment,
        name            varchar(100) not null,
        primary key (author_id)
);

create table book (
        book_id         int auto_increment,
        isbn            varchar(13) not null unique,
        title           varchar(100) not null,
        publisher       varchar(200) not null,
        page_count      int not null check (page_count > 0),
        genre           varchar(50) not null,
        description     text,
        primary key (book_id)
);

create table author_book (
        book_id         int not null,
        author_id       int not null,
        primary key (book_id, author_id),
        foreign key (book_id) references book(book_id),
        foreign key (author_id) references author(author_id)
);

create table book_copy (
        copy_id int auto_increment,
        book_id         int not null,
        location        varchar(100) not null,
        primary key (copy_id),
        foreign key (book_id) references book(book_id)
);

create table loan (
        loan_id         int auto_increment,
        user_id         int not null,
        copy_id         int not null,
        loan_date       datetime not null default current_timestamp,
        return_date     datetime not null check (return_date > loan_date),
        returned_at     datetime default null check (returned_at is null or returned_at >= loan_date),
        primary key (loan_id),
        foreign key (user_id) references user(id),
        foreign key (copy_id) references book_copy(copy_id)
);

-- Password Hashing and User Registration

delimiter //
create procedure register_user (
        in p_name               varchar(100),
        in p_address            varchar(100),
        in p_phone_number       varchar(20),
        in p_password           varchar(255),
        in p_email              varchar(100)
)
begin
        declare v_salt  varbinary(16);
        declare v_hash  varchar(128);

        set v_salt = random_bytes(16);

        set v_hash = sha2(concat(v_salt, p_password), 512);

        insert into user (name, address, phone_number, password, email, salt) values (p_name, p_address, p_phone_number, v_hash, p_email, v_salt);

end //
delimiter ;

-- Trigger
DELIMITER //

CREATE TRIGGER prevent_author_deletion
BEFORE DELETE ON author
FOR EACH ROW
BEGIN

    IF EXISTS (
        SELECT 1
        FROM author_book
        WHERE author_id = OLD.author_id
    ) THEN

        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Cannot delete author. Please delete all books associated with the author';

    END IF;

END //

DELIMITER ;
-- Cursor








