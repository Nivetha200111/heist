<?php
// SEALED. Creates the accounts, pages and locks in truth.json. Password: HEIST_PASSWORD.
use MediaWiki\Auth\AuthManager;
use MediaWiki\CommentStore\CommentStoreComment;
use MediaWiki\Content\ContentHandler;
use MediaWiki\Maintenance\Maintenance;
use MediaWiki\Permissions\UltimateAuthority;
use MediaWiki\Revision\SlotRecord;
use MediaWiki\Title\Title;
use MediaWiki\User\User;

class HeistSeed extends Maintenance {
	public function execute() {
		global $heist, $heistLevel;
		$s = $this->getServiceContainer();
		$root = User::newSystemUser( User::MAINTENANCE_SCRIPT_USER, [ 'steal' => true ] );
		$dbw = $this->getPrimaryDB();
		$password = getenv( 'HEIST_PASSWORD' );
		$groups = [ 'trusted' => 'trusted', 'administrator' => 'sysop' ];
		foreach ( $heist['accounts'] as [ 'name' => $name, 'kind' => $kind, 'days' => $days, 'edits' => $edits ] ) {
			if ( $kind === 'anonymous' ) {
				continue;
			}
			$u = $s->getUserFactory()->newFromName( $name );
			$this->must( $s->getAuthManager()->autoCreateUser(
				$u, AuthManager::AUTOCREATE_SOURCE_MAINT, false, true, new UltimateAuthority( $root ) ) );
			if ( isset( $groups[$kind] ) ) {
				$s->getUserGroupManager()->addUserToGroup( $u, $groups[$kind] );
			}
			$this->must( $u->changeAuthenticationData(
				[ 'username' => $name, 'password' => $password, 'retype' => $password ] ) );
			$dbw->newUpdateQueryBuilder()->update( 'user' )
				->set( [ 'user_registration' => $dbw->timestamp( time() - $days * 86400 - 60 ), 'user_editcount' => $edits ] )
				->where( [ 'user_id' => $u->getId() ] )->caller( __METHOD__ )->execute();
			if ( $kind === 'blocked' ) {
				// No autoblock: every account shares one address, so it would block them all.
				$this->must( $s->getBlockUserFactory()->newBlockUser(
					$name, $root, 'infinity', 'Blocked by an administrator', [ 'isAutoblocking' => false ] )->placeBlockUnsafe() );
			}
		}
		// Proper names for the trusted group, so the screens read naturally.
		$this->write( $root, 'MediaWiki:Group-trusted', 'Trusted editors' );
		$this->write( $root, 'MediaWiki:Protect-level-trusted', 'Allow only trusted editors' );
		$this->write( $root, 'MediaWiki:Restriction-level-trusted', 'trusted editors only' );
		foreach ( $heist['pages'] as $title => [ 'edit' => $edit, 'move' => $move ] ) {
			$this->write( $root, $title, "A short article about $title." );
			if ( $heistLevel[$edit] || $heistLevel[$move] ) {
				$cascade = false;
				$page = $s->getWikiPageFactory()->newFromTitle( Title::newFromText( $title ) );
				$this->must( $page->doUpdateRestrictions(
					[ 'edit' => $heistLevel[$edit], 'move' => $heistLevel[$move] ], [], $cascade, 'Page settings', $root ) );
			}
		}
		$this->output( "seeded\n" );
	}

	private function write( User $user, string $title, string $text ) {
		$t = Title::newFromText( $title );
		$up = $this->getServiceContainer()->getWikiPageFactory()->newFromTitle( $t )->newPageUpdater( $user );
		$up->setContent( SlotRecord::MAIN, ContentHandler::makeContent( $text, $t ) );
		$up->saveRevision( CommentStoreComment::newUnsavedComment( 'Start page' ) );
		$this->must( $up->getStatus() );
	}

	private function must( $status ) {
		if ( !$status->isOK() ) {
			$this->fatalError( $status );
		}
	}
}
return HeistSeed::class;
