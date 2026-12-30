<?php
// SEALED. The wiki's hidden rules, read from truth.json so they are written down only once.
// scripts/setup_app.py load copies this file to sealed/app/settings.php.
$heist = json_decode( file_get_contents( __DIR__ . '/../truth.json' ), true );
$heistLevel = [ 'everyone' => '', 'established' => 'autoconfirmed', 'trusted' => 'trusted', 'administrators' => 'sysop' ];

$wgGroupPermissions['*']['edit'] = $heist['anonymous_can_edit'];
$wgGroupPermissions['user']['edit'] = true;
$wgAutoConfirmAge = $heist['established_min_days'] * 86400;
$wgAutoConfirmCount = $heist['established_min_edits'];
$wgGroupPermissions['user']['move'] = $heist['who_can_move'] === 'everyone';
$wgGroupPermissions['autoconfirmed']['move'] = $heist['who_can_move'] === 'established';
$wgGroupPermissions['trusted']['move'] = true;
$wgGroupPermissions['sysop']['move'] = true;

$wgRestrictionLevels = [ '', 'autoconfirmed', 'trusted', 'sysop' ];
$wgGroupPermissions['trusted']['trusted'] = true;
$wgGroupPermissions['trusted']['editsemiprotected'] = true;
$wgGroupPermissions['sysop']['trusted'] = true;

// Not rules under test: keep them out of the way.
$wgRateLimits = [];
$wgEnableEmail = false;
$wgDefaultSkin = 'vector'; // the classic Wikipedia look
