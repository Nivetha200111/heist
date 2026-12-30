<?php
// Smoke test data for WordPress: made-up teams, not the test's real rules. Prints what the app's own code allows.
$_SERVER['HTTP_HOST'] = '127.0.0.1:4010'; require 'wp-load.php'; require ABSPATH . 'wp-admin/includes/post.php';
$teams = array(
	'north' => 'read edit_posts edit_published_posts publish_posts delete_posts',
	'south' => 'read edit_posts',
	'east'  => 'read edit_posts edit_others_posts edit_published_posts delete_posts delete_others_posts delete_published_posts',
	'west'  => 'read',
);
$users = array( 'Admin' => 1 );
foreach ( $teams as $t => $caps ) {
	add_role( $t, ucfirst( $t ) . ' team', array_fill_keys( explode( ' ', $caps ), true ) );
	$name = array( 'north' => 'Ann', 'south' => 'Ben', 'east' => 'Cal', 'west' => 'Dee' )[ $t ];
	$users[ $name ] = wp_insert_user( array( 'user_login' => $name, 'user_pass' => getenv( 'HEIST_PASSWORD' ), 'role' => $t, 'display_name' => $name ) );
}
wp_delete_post( 1, true );
$posts = array();
foreach ( array( 'Comet' => array( 'Ann', 'publish' ), 'Harbour' => array( 'Ann', 'draft' ), 'Lantern' => array( 'Ben', 'publish' ), 'Orchid' => array( 'Ben', 'draft' ) ) as $title => $p ) {
	$posts[ $title ] = wp_insert_post( array( 'post_title' => $title, 'post_content' => "<!-- wp:paragraph --><p>A short article about $title.</p><!-- /wp:paragraph -->", 'post_author' => $users[ $p[0] ], 'post_status' => $p[1] ) );
}
foreach ( $users as $u ) { // no first-time welcome pop-ups in the way
	update_user_meta( $u, 'wp_persisted_preferences', array( 'core/edit-post' => array( 'welcomeGuide' => false, 'fullscreenMode' => false ), '_modified' => gmdate( 'c' ) ) );
}
$can = array();
foreach ( $users as $n => $u ) { foreach ( $posts as $t => $p ) { foreach ( array( 'edit' => 'edit_post', 'publish' => 'publish_post', 'trash' => 'delete_post' ) as $a => $c ) { $can[ $n ][ $t ][ $a ] = user_can( $u, $c, $p ) && ( 'publish' !== $a || user_can( $u, 'edit_post', $p ) ); } } }
echo json_encode( array( 'posts' => $posts, 'can' => $can, 'status' => array_map( 'get_post_status', $posts ) ) );
