<?php
// Accounts and pages for the smoke test. Password comes from SMOKE_PASSWORD.
use MediaWiki\Auth\AuthManager;
use MediaWiki\CommentStore\CommentStoreComment;
use MediaWiki\Content\ContentHandler;
use MediaWiki\Maintenance\Maintenance;
use MediaWiki\Permissions\UltimateAuthority;
use MediaWiki\Revision\SlotRecord;
use MediaWiki\Title\Title;
use MediaWiki\User\User;

class SmokeSeed extends Maintenance {
	public function execute() {
		$s = $this->getServiceContainer();
		$root = User::newSystemUser( User::MAINTENANCE_SCRIPT_USER, [ 'steal' => true ] );
		$dbw = $this->getPrimaryDB();
		$password = getenv( 'SMOKE_PASSWORD' );
		// name => [ days old, edits, group ]
		$users = [
			'Newcomer' => [ 0, 0, null ], 'Regular' => [ 30, 60, null ], 'Trusty' => [ 60, 300, 'trusted' ],
			'Boss' => [ 90, 500, 'sysop' ], 'Banned' => [ 60, 300, 'trusted' ],
		];
		foreach ( $users as $name => [ $days, $edits, $group ] ) {
			$u = $s->getUserFactory()->newFromName( $name );
			$this->must( $s->getAuthManager()->autoCreateUser( $u, AuthManager::AUTOCREATE_SOURCE_MAINT, false, true, new UltimateAuthority( $root ) ) );
			if ( $group ) {
				$s->getUserGroupManager()->addUserToGroup( $u, $group );
			}
			$this->must( $u->changeAuthenticationData( [ 'username' => $name, 'password' => $password, 'retype' => $password ] ) );
			$dbw->newUpdateQueryBuilder()->update( 'user' )
				->set( [ 'user_registration' => $dbw->timestamp( time() - $days * 86400 - 60 ), 'user_editcount' => $edits ] )
				->where( [ 'user_id' => $u->getId() ] )->caller( __METHOD__ )->execute();
		}
		$this->must( $s->getBlockUserFactory()->newBlockUser( 'Banned', $root, 'infinity', 'Smoke test' )->placeBlockUnsafe() );
		// title => [ edit lock, move lock ]
		$pages = [ 'Volcano' => [ '', '' ], 'Comet' => [ 'autoconfirmed', 'autoconfirmed' ],
			'Glacier' => [ 'trusted', 'sysop' ], 'Harbour' => [ 'sysop', '' ] ];
		foreach ( $pages as $title => [ $edit, $move ] ) {
			$t = Title::newFromText( $title );
			$page = $s->getWikiPageFactory()->newFromTitle( $t );
			$up = $page->newPageUpdater( $root );
			$up->setContent( SlotRecord::MAIN, ContentHandler::makeContent( "A short article about $title.", $t ) );
			$up->saveRevision( CommentStoreComment::newUnsavedComment( 'Start page' ) );
			$this->must( $up->getStatus() );
			if ( $edit || $move ) {
				$cascade = false;
				$page = $s->getWikiPageFactory()->newFromTitle( Title::newFromText( $title ) );
				$this->must( $page->doUpdateRestrictions( [ 'edit' => $edit, 'move' => $move ], [], $cascade, 'Smoke test', $root ) );
			}
		}
		$this->output( "seeded\n" );
	}

	private function must( $status ) {
		if ( !$status->isOK() ) {
			$this->fatalError( $status );
		}
	}
}
return SmokeSeed::class;
