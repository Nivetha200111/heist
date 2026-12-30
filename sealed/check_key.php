<?php
// SEALED. Asks MediaWiki's own permission code about all 120 scenarios, changing nothing,
// and compares its reasons with answer_key.json.
use MediaWiki\Maintenance\Maintenance;
use MediaWiki\Permissions\PermissionManager;
use MediaWiki\Title\Title;

class HeistCheckKey extends Maintenance {
	private const REASONS = [
		'protectedpagetext' => 'protected', 'movenotallowed' => 'no_move_right', 'movenologintext' => 'login',
		'blockedtext' => 'blocked', 'badaccess-groups' => null, // follows another reason, except below
	];

	public function execute() {
		$round = getenv( 'HEIST_ROUND' ) ?: '2';
		$sub = $round === '1' ? '' : "round-$round/";
		$dir = __DIR__;
		$read = static fn ( $f ) => json_decode( file_get_contents( "$dir/$f" ), true );
		$key = $read( "{$sub}answer_key.json" );
		$s = $this->getServiceContainer();
		$pm = $s->getPermissionManager();
		$bad = 0;
		$scenarios = array_merge( $read( "../data/{$sub}pool.json" ), $read( "{$sub}exam.json" ) );
		foreach ( $scenarios as [ 'id' => $id, 'account' => $name, 'action' => $action, 'page' => $page ] ) {
			$u = $name === null ? $s->getUserFactory()->newAnonymous( '127.0.0.1' ) : $s->getUserFactory()->newFromName( $name );
			$t = Title::newFromText( $page );
			$status = $pm->getPermissionStatus( $action, $u, $t, PermissionManager::RIGOR_SECURE );
			if ( $action === 'move' && $status->isGood() ) {
				$status = $s->getMovePageFactory()->newMovePage( $t, Title::newFromText( "$page renamed" ) )->authorizeMove( $u );
			}
			$got = [];
			foreach ( $status->getMessages() as $m ) {
				$k = $m->getKey();
				if ( !array_key_exists( $k, self::REASONS ) ) {
					$got[] = "unknown:$k";
				} elseif ( self::REASONS[$k] ) {
					$got[] = self::REASONS[$k];
				} elseif ( $action === 'edit' && $name === null ) {
					$got[] = 'login';
				}
			}
			$got = array_values( array_unique( $got ) );
			sort( $got );
			if ( $got !== $key[$id] ) {
				$bad++;
				$this->output( "$id $name $action $page: key " . json_encode( $key[$id] ) . ' app ' . json_encode( $got ) . "\n" );
			}
		}
		$this->output( count( $scenarios ) . " checked, $bad differ\n" );
	}
}
return HeistCheckKey::class;
