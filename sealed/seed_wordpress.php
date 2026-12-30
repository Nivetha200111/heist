<?php
// SEALED. Load one round's teams, people and posts into a clean WordPress. Argument: the round's truth.json.
require 'wp-load.php';
global $wpdb;
$truth = json_decode( file_get_contents( $argv[1] ), true );
$ids   = array();
foreach ( $truth['teams'] as $team => $can ) {
	add_role( strtolower( $team ), "$team team", array_filter( $can ) + array( 'read' => true ) );
	$name = $truth['people'][ $team ];
	$ids[ $team ] = wp_insert_user( array( 'user_login' => $name, 'user_pass' => getenv( 'HEIST_PASSWORD' ), 'role' => strtolower( $team ), 'display_name' => $name ) );
	if ( is_wp_error( $ids[ $team ] ) ) { exit( 1 ); }
	// No first-time welcome pop-ups in the way.
	update_user_meta( $ids[ $team ], 'wp_persisted_preferences', array( 'core/edit-post' => array( 'welcomeGuide' => false, 'fullscreenMode' => false ), '_modified' => gmdate( 'c' ) ) );
}
foreach ( get_posts( array( 'post_type' => array( 'post', 'page' ), 'post_status' => 'any', 'numberposts' => -1 ) ) as $p ) { wp_delete_post( $p->ID, true ); }
foreach ( $truth['posts'] as $n => $p ) {
	$id   = wp_insert_post( array( 'post_title' => $p['title'], 'post_content' => "<!-- wp:paragraph --><p>A short article about {$p['title']}.</p><!-- /wp:paragraph -->", 'post_author' => $ids[ $p['team'] ], 'post_status' => 'published' === $p['status'] ? 'publish' : 'draft' ) );
	$when = gmdate( 'Y-m-d H:i:s', gmmktime( 9, 0, 0, 12, 28 - $n, 2026 ) ); // fixed dates, one a day
	$wpdb->update( $wpdb->posts, array( 'post_date' => $when, 'post_date_gmt' => $when, 'post_modified' => $when, 'post_modified_gmt' => $when ), array( 'ID' => $id ) );
}
echo count( $ids ) . ' people, ' . wp_count_posts()->publish . ' published, ' . wp_count_posts()->draft . " drafts\n";
