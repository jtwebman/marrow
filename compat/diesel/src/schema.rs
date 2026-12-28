// @generated automatically by Diesel CLI.

pub mod sql_types {
    #[derive(diesel::query_builder::QueryId, diesel::sql_types::SqlType)]
    #[diesel(postgres_type(name = "ticket_state"))]
    #[diesel(enum_type)]
    pub struct TicketState;
}

pub mod rust_types {
#[derive(Clone, Copy, Debug, Eq, PartialEq, diesel::types::Enum)]
        #[diesel(sql_type = super::sql_types::TicketState)]
        pub enum TicketState {
        #[diesel(rename = "open")]
            Open,
            #[diesel(rename = "closed")]
            Closed,
        }




}

diesel::table! {
    comments (id) {
        id -> Int4,
        post_id -> Int4,
        user_id -> Int4,
        body -> Text,
        created_at -> Timestamptz,
        updated_at -> Nullable<Timestamptz>,
    }
}

diesel::table! {
    post_tags (post_id, tag_id) {
        post_id -> Int4,
        tag_id -> Int4,
    }
}

diesel::table! {
    posts (id) {
        id -> Int4,
        user_id -> Int4,
        title -> Text,
        body -> Text,
        views -> Int4,
        published -> Bool,
        created_at -> Timestamptz,
        updated_at -> Nullable<Timestamptz>,
    }
}

diesel::table! {
    samples (id) {
        id -> Int4,
        token -> Nullable<Uuid>,
        day -> Nullable<Date>,
        at -> Nullable<Timestamptz>,
        wall -> Nullable<Timestamp>,
        price -> Nullable<Numeric>,
        ratio -> Nullable<Float8>,
        big -> Nullable<Int8>,
        flag -> Nullable<Bool>,
        doc -> Nullable<Jsonb>,
        words -> Nullable<Array<Nullable<Text>>>,
        numbers -> Nullable<Array<Nullable<Int4>>>,
    }
}

diesel::table! {
    tags (id) {
        id -> Int4,
        name -> Text,
    }
}

diesel::table! {
    use diesel::sql_types::*;
    use super::sql_types::TicketState;

    tickets (id) {
        id -> Int4,
        title -> Text,
        state -> TicketState,
    }
}

diesel::table! {
    users (id) {
        id -> Int4,
        #[max_length = 200]
        email -> Varchar,
        name -> Text,
        score -> Int4,
        created_at -> Timestamptz,
        updated_at -> Nullable<Timestamptz>,
        bio -> Nullable<Text>,
    }
}

diesel::joinable!(comments -> posts (post_id));
diesel::joinable!(comments -> users (user_id));
diesel::joinable!(post_tags -> posts (post_id));
diesel::joinable!(post_tags -> tags (tag_id));
diesel::joinable!(posts -> users (user_id));

diesel::allow_tables_to_appear_in_same_query!(
    comments,post_tags,posts,samples,tags,tickets,users,);
