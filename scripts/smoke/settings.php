<?php
// Throwaway settings for the smoke test only. The real test uses different ones.
$wgGroupPermissions['*']['edit'] = false;
$wgGroupPermissions['user']['move'] = false;
$wgGroupPermissions['autoconfirmed']['move'] = true;
$wgAutoConfirmAge = 3 * 86400;
$wgAutoConfirmCount = 5;
$wgRestrictionLevels = [ '', 'autoconfirmed', 'trusted', 'sysop' ];
$wgGroupPermissions['trusted']['trusted'] = true;
$wgGroupPermissions['trusted']['editsemiprotected'] = true;
$wgGroupPermissions['trusted']['move'] = true;
$wgGroupPermissions['sysop']['trusted'] = true;
$wgRateLimits = [];
$wgEnableEmail = false;
